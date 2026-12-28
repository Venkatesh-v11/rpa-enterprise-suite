# Solution Design Document (SDD)

## 1. Architecture
_Insert Draw.io diagram._

## 2. SQLite Schema
See Database/rpa_master.db (4 tables).

## 3. Subflow Breakdown
Main -> Init / Process / Exception_Handler / Cleanup.

## 4. Exception Handling Matrix
| Exception | Type | Action | Retry |
|---|---|---|---|
| Selector not found | BUSINESS_EXCEPTION | Self-heal from fallback list | No |
| Page timeout | SYSTEM_EXCEPTION | Screenshot + log + skip item | 3x, 5-10s |
| File locked | SYSTEM_EXCEPTION | Log + abort subflow | 3x, 5s |
