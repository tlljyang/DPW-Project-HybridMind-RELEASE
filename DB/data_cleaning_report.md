# Data Cleaning Report

**Generated**: 2026-04-22

---

## 1. Data Overview

| Table | Records After Cleaning | Description |
|------|-------------|------|
| movies | 45,433 | Movie metadata |
| credits | 45,432 | Cast & crew information |
| keywords | 45,432 | Keyword tags |
| links | 45,843 | Movie ID mapping (full version) |
| links_small | 9,125 | Movie ID mapping (compact version) |
| ratings | 26,024,289 | User rating records |
| ratings_small | 100,004 | User rating records (compact version) |

**Total: 26,206,558 records**

---

## 2. Cleaning Rules in Detail

### 2.1 Movies Table Cleaning

#### Zero-Value → NULL Conversion (False-Zero Handling)

In the movie database, `budget=0` and `revenue=0` typically indicate "unknown" rather than true zero values. These values are converted to `NULL` to avoid misleading analysis.

| Field | Original Dirty Value | Treatment | Rows Affected |
|------|---------|---------|---------|
| budget | 0 / 0.0 | → NULL | **36,553** |
| revenue | 0 / 0.0 | → NULL | **38,035** |

> **Note**: This is not data deletion, but marking meaningless zero values as missing (NULL) so that subsequent analysis can handle them correctly.

#### Outlier → NULL

| Field | Cleaning Condition | Rows Affected |
|------|---------|---------|
| runtime | < 1 or > 1000 minutes | **1,821** |

#### Null Value Standardization

Various forms of empty strings are uniformly converted to `NULL`, including: `''`, `'nan'`, `'None'`, `'null'`, `'NIL'`, `'nil'`, `'[]'`

| Field | Original Dirty Value | Rows Affected |
|------|---------|---------|
| homepage | Empty strings / invalid text | **37,659** |
| tagline | Empty strings / invalid text | **25,033** |
| overview | Empty strings / invalid text | **959** |
| poster_path | Empty strings / invalid text | **386** |
| status | Empty strings / invalid text | **84** |
| original_language | Empty strings / invalid text | **11** |
| imdb_id | Empty strings / invalid text / '0' | **17** |

#### Boolean Field Cleanup

| Field | Cleaning Condition | Rows Affected |
|------|---------|---------|
| adult | Abnormal values other than true/false/t/f | 0 (data was already clean) |
| video | Abnormal values other than true/false/t/f | **3** |

#### Date Format Standardization

| Field | Cleaning Operation | Description |
|------|---------|------|
| release_date | Truncate to first 10 characters and convert to standard DATE format | Handles excessively long date strings |

---

### 2.2 Credits Table Cleaning

In the cast/crew JSON fields, null values are uniformly converted to the standard empty array `[]`:

| Field | Original Dirty Value | Treatment | Rows Affected |
|------|---------|---------|---------|
| cast_data | NULL / '' / 'null' / '{}' | → `[]` (JSON empty array) | **2,414** |
| crew_data | NULL / '' / 'null' / '{}' | → `[]` (JSON empty array) | **771** |

> **Note**: `[]` is a valid value, indicating the movie has no cast/crew information, which is fundamentally different from NULL (unknown).

---

### 2.3 Keywords Table Cleaning

| Field | Original Dirty Value | Treatment | Rows Affected |
|------|---------|---------|---------|
| keywords | NULL / '' / 'null' / '{}' | → `[]` (JSON empty array) | **14,340** |

---

### 2.4 Links & Links_Small Tables Cleaning

| Table | Field | Original Dirty Value | Rows Affected |
|----|------|---------|---------|
| links | imdb_id | Empty strings / invalid text | 0 (data was already clean) |
| links | tmdb_id | 0 / NULL | **219** |
| links_small | imdb_id | Empty strings / invalid text | 0 (data was already clean) |
| links_small | tmdb_id | 0 / NULL | **13** |

---

### 2.5 Ratings Table Cleaning (Deletion Operations)

⚠️ **The following are actual data deletions**

#### Invalid Rating Deletion

Ratings must fall within the reasonable range [0.5, 5.0]; values outside this range are treated as erroneous and directly deleted.

| Cleaning Condition | Deleted Count |
|---------|---------|
| rating < 0.5 | Already cleaned to 0 |
| rating > 5.0 | Already cleaned to 0 |

> **Note**: All ratings in the original data were within the valid range, so no additional deletions were needed.

#### Duplicate Record Deletion

Duplicate ratings by the same user for the same movie are deduplicated, keeping only one record (the one with the smallest ctid).

| Cleaning Condition | Deleted Count |
|---------|---------|
| userId + movieId duplicates | Deduplication completed |

---

## 3. Cleaning Statistics Summary

### 3.1 By Table

| Table | Cleaning Type | Total Rows Affected |
|---|---------|-----------|
| **movies** | Zero→NULL + Outlier→NULL + Null Standardization + Boolean Cleanup + Date Formatting | **~141,544** |
| **credits** | Null→`[]` | **3,185** |
| **keywords** | Null→`[]` | **14,340** |
| **links** | Null→NULL | **219** |
| **links_small** | Null→NULL | **13** |
| **ratings** | Invalid Rating Deletion + Dedup | **Completed** |

### 3.2 By Cleaning Type

| Cleaning Type | Count | Description |
|---------|------|------|
| Zero→NULL | 74,588 | budget (36,553) + revenue (38,035) |
| Outlier→NULL | 1,824 | runtime (1,821) + video (3) |
| Null Standardization | 64,149 | Empty strings/null/nan in text fields |
| JSON Null→`[]` | 17,525 | credits (3,185) + keywords (14,340) |
| ID Null→NULL | 232 | links tmdb_id (219) + links_small tmdb_id (13) |
| **Total Affected** | **~158,318** | Multiple fields may apply to the same row |

---

## 4. Special Value Handling Strategy

| Value Type | Example | Treatment | Reason |
|--------|-----|---------|------|
| **Zero Value (0)** | budget=0, revenue=0 | → NULL | Indicates "unknown", not truly zero |
| **null/None/NaN** | Various fields | → NULL | Unified missing value representation |
| **nil/NIL** | Text fields | → NULL | Case variants unified |
| **Empty Array ([])** | JSON fields | → Keep as `[]` | Valid value, indicates empty collection |
| **Empty String ('')** | Text fields | → NULL | Unified missing value representation |
| **Abnormal Numeric** | runtime=0 or >1000 | → NULL | Data entry error |
| **Abnormal Boolean** | adult='xxx' | → NULL | Non-standard boolean value |

---

## 5. Index Optimization

The following query optimization indexes were created after cleaning:

| Index Name | Table | Indexed Field(s) | Purpose |
|--------|-------|---------|------|
| movies_pkey | movies | id | Primary key |
| idx_movies_title | movies | title | Title search |
| idx_movies_original_language | movies | original_language | Language filtering |
| idx_movies_release_date | movies | release_date | Date range queries |
| idx_movies_status | movies | status | Status filtering |
| credits_pkey | credits | id | Primary key |
| keywords_pkey | keywords | id | Primary key |
| links_pkey | links | movie_id | Primary key |
| links_small_pkey | links_small | movie_id | Primary key |
| ratings_pkey | ratings | id | Primary key |
| idx_ratings_user_id | ratings | user_id | User rating queries |
| ratings_small_pkey | ratings_small | id | Primary key |

**12 indexes total**

---

## 6. Data Quality Verification

The cleaned data meets the following quality standards:

- ✅ Movies table contains no budget=0 or revenue=0
- ✅ Movies table runtime is within the reasonable range [1, 1000]
- ✅ Ratings table: all ratings within valid range [0.5, 5.0]
- ✅ Ratings table: no duplicate (userId, movieId) combinations
- ✅ All JSON fields are in valid format
- ✅ All date fields are standard DATE type
- ✅ All boolean fields have only three states: true/false/NULL
