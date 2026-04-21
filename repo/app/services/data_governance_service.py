"""
Data governance service: validation, versioning, lineage, batch imports, rollback.
"""

import re
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.data_governance import (
    DataVersion, DataLineage, BatchImport, BatchImportDetail,
    CodingRule, BatchImportStatus, BatchRowStatus, RuleType,
)
from app.models.data_dict import DataDictionary

logger = logging.getLogger(__name__)


# ---- Coding Rules ----

def create_coding_rule(db: Session, org_id: int, data: dict) -> CodingRule:
    rule = CodingRule(
        org_id=org_id, entity_type=data["entity_type"], field_name=data["field_name"],
        rule_type=data["rule_type"], rule_config=data.get("rule_config", {}),
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


def list_coding_rules(db: Session, org_id: int, entity_type: str | None = None) -> list[CodingRule]:
    q = db.query(CodingRule).filter(CodingRule.org_id == org_id, CodingRule.is_active.is_(True))
    if entity_type:
        q = q.filter(CodingRule.entity_type == entity_type)
    return q.all()


# ---- Quality Validation ----

def _validate_row(row: dict, rules: list[CodingRule], all_rows: list[dict], row_idx: int) -> list[dict]:
    errors = []
    for rule in rules:
        field = rule.field_name
        value = row.get(field)
        cfg = rule.rule_config

        if rule.rule_type == RuleType.REQUIRED:
            if value is None or (isinstance(value, str) and value.strip() == ""):
                errors.append({"field": field, "rule": "required", "message": f"Field '{field}' is required"})

        elif rule.rule_type == RuleType.UNIQUE:
            for i, other in enumerate(all_rows):
                if i != row_idx and other.get(field) == value and value is not None:
                    errors.append({"field": field, "rule": "unique", "message": f"Duplicate value '{value}' for '{field}'"})
                    break

        elif rule.rule_type == RuleType.RANGE:
            if value is not None:
                try:
                    num_val = float(value)
                    min_val = cfg.get("min")
                    max_val = cfg.get("max")
                    if min_val is not None and num_val < float(min_val):
                        errors.append({"field": field, "rule": "range", "message": f"Value {value} below minimum {min_val}"})
                    if max_val is not None and num_val > float(max_val):
                        errors.append({"field": field, "rule": "range", "message": f"Value {value} above maximum {max_val}"})
                except (ValueError, TypeError):
                    errors.append({"field": field, "rule": "range", "message": f"Non-numeric value for range check"})

        elif rule.rule_type == RuleType.REGEX:
            if value is not None and cfg.get("pattern"):
                if not re.match(cfg["pattern"], str(value)):
                    errors.append({"field": field, "rule": "regex", "message": f"Value does not match pattern"})

        elif rule.rule_type == RuleType.ENUM:
            if value is not None and cfg.get("values"):
                if str(value) not in [str(v) for v in cfg["values"]]:
                    errors.append({"field": field, "rule": "enum", "message": f"Value not in allowed set"})

    return errors


# ---- Batch Import ----

def process_batch_import(db: Session, org_id: int, user_id: int, entity_type: str,
                         filename: str, rows: list[dict]) -> BatchImport:
    batch = BatchImport(
        org_id=org_id, entity_type=entity_type, filename=filename,
        total_rows=len(rows), created_by=user_id,
    )
    db.add(batch)
    db.flush()

    rules = list_coding_rules(db, org_id, entity_type)
    success_count = 0
    error_count = 0

    for idx, row in enumerate(rows):
        errors = _validate_row(row, rules, rows, idx)
        if errors:
            detail = BatchImportDetail(
                batch_id=batch.id, row_number=idx + 1,
                status=BatchRowStatus.ERROR, data=row, error_details={"errors": errors},
            )
            error_count += 1
        else:
            detail = BatchImportDetail(
                batch_id=batch.id, row_number=idx + 1,
                status=BatchRowStatus.SUCCESS, data=row,
            )
            success_count += 1
        db.add(detail)

    batch.success_count = success_count
    batch.error_count = error_count
    batch.status = BatchImportStatus.COMPLETED
    batch.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(batch)
    return batch


def get_batch_import(db: Session, batch_id: int, org_id: int) -> BatchImport:
    batch = db.query(BatchImport).filter(BatchImport.id == batch_id, BatchImport.org_id == org_id).first()
    if not batch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch import not found")
    return batch


def get_batch_details(db: Session, batch_id: int, org_id: int, status_filter: str | None = None) -> list[BatchImportDetail]:
    """Get row-level details for a batch import, validated by org ownership."""
    # Verify batch belongs to org
    batch = db.query(BatchImport).filter(BatchImport.id == batch_id, BatchImport.org_id == org_id).first()
    if not batch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch import not found")
    q = db.query(BatchImportDetail).filter(BatchImportDetail.batch_id == batch_id)
    if status_filter:
        q = q.filter(BatchImportDetail.status == status_filter)
    return q.order_by(BatchImportDetail.row_number).all()


# ---- Data Versioning ----

def create_version(db: Session, org_id: int, user_id: int, entity_type: str,
                   entity_id: str, snapshot_data: dict, change_summary: str | None = None) -> DataVersion:
    latest = (
        db.query(DataVersion)
        .filter(DataVersion.org_id == org_id, DataVersion.entity_type == entity_type,
                DataVersion.entity_id == entity_id)
        .order_by(DataVersion.version_number.desc())
        .first()
    )
    version_number = (latest.version_number + 1) if latest else 1

    version = DataVersion(
        org_id=org_id, entity_type=entity_type, entity_id=entity_id,
        version_number=version_number, snapshot_data=snapshot_data,
        change_summary=change_summary, created_by=user_id,
    )
    db.add(version)

    lineage = DataLineage(
        org_id=org_id, entity_type=entity_type, entity_id=entity_id,
        operation="version_created", source="manual",
        details={"version_number": version_number, "change_summary": change_summary},
        performed_by=user_id,
    )
    db.add(lineage)
    db.commit()
    db.refresh(version)
    return version


def get_version_history(db: Session, org_id: int, entity_type: str, entity_id: str) -> list[DataVersion]:
    return (
        db.query(DataVersion)
        .filter(DataVersion.org_id == org_id, DataVersion.entity_type == entity_type,
                DataVersion.entity_id == entity_id)
        .order_by(DataVersion.version_number.desc())
        .all()
    )


def rollback_to_version(db: Session, org_id: int, user_id: int, entity_type: str,
                        entity_id: str, version_number: int) -> DataVersion:
    target = (
        db.query(DataVersion)
        .filter(DataVersion.org_id == org_id, DataVersion.entity_type == entity_type,
                DataVersion.entity_id == entity_id, DataVersion.version_number == version_number)
        .first()
    )
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Version not found")

    new_version = create_version(
        db, org_id, user_id, entity_type, entity_id,
        target.snapshot_data, f"Rollback to version {version_number}",
    )
    lineage = DataLineage(
        org_id=org_id, entity_type=entity_type, entity_id=entity_id,
        operation="rollback", source=f"version_{version_number}",
        details={"from_version": version_number, "new_version": new_version.version_number},
        performed_by=user_id,
    )
    db.add(lineage)
    db.commit()
    return new_version


def get_lineage(db: Session, org_id: int, entity_type: str, entity_id: str) -> list[DataLineage]:
    return (
        db.query(DataLineage)
        .filter(DataLineage.org_id == org_id, DataLineage.entity_type == entity_type,
                DataLineage.entity_id == entity_id)
        .order_by(DataLineage.created_at.desc())
        .all()
    )


# ---- Data Dictionary ----

def create_data_dict_entry(db: Session, org_id: int, data: dict) -> DataDictionary:
    existing = db.query(DataDictionary).filter(
        DataDictionary.org_id == org_id, DataDictionary.category == data["category"],
        DataDictionary.code == data["code"],
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Dictionary entry already exists")
    entry = DataDictionary(org_id=org_id, **data)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_data_dict(db: Session, org_id: int, category: str | None = None) -> list[DataDictionary]:
    q = db.query(DataDictionary).filter(DataDictionary.org_id == org_id)
    if category:
        q = q.filter(DataDictionary.category == category)
    return q.order_by(DataDictionary.sort_order).all()


def update_data_dict_entry(db: Session, entry_id: int, org_id: int, data: dict) -> DataDictionary:
    entry = db.query(DataDictionary).filter(DataDictionary.id == entry_id, DataDictionary.org_id == org_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dictionary entry not found")
    for key, value in data.items():
        if value is not None:
            setattr(entry, key, value)
    db.commit()
    db.refresh(entry)
    return entry
