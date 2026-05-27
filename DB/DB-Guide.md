## Database Connection Information
Database: PostgreSQL (has more features than MySQL)\
Public connection info:
```
host: xxx.xxx
port: 123456
user: ''
password: ''
database: dpw
(Permission: currently read-only, the database is too large)
```

## Data Cleaning

Full database data cleaning completed (2026-04-22), see [Data Cleaning Report](./data_cleaning_report.md). Main cleaning tasks:

- **Zero values→NULL**: budget=0 / revenue=0 converted to NULL (indicating "unknown" rather than truly zero), 74,588 occurrences
- **Outliers→NULL**: runtime < 1 or > 1000 minutes converted to NULL, 1,821 occurrences
- **Null standardization**: Unified `''`, `nan`, `None`, `null`, `NIL`, `nil`, `[]` etc. into NULL, 64,149 occurrences
- **JSON empty→[]**: NULL/empty strings/`{}` in credits/keywords tables converted to standard empty array `[]`, 17,525 occurrences
- **Invalid rating deletion**: Records with rating < 0.5 or > 5.0 deleted
- **Duplicate rating dedup**: Only one rating kept per user per movie
- **Boolean field cleanup**: Non-standard boolean values in adult/video converted to NULL
- **Date format standardization**: Oversized release_date strings truncated to standard DATE format

## Database Structure
*Auto-generated below*

---

*Information submitted in Template below*

### System Modeling Information

#### Entity Sets

The database `dpw` contains the following main tables, linked via foreign keys:

1. **movies** (`id`, `title`, `budget`, `revenue`, `release_date`, `vote_average`, `vote_count`, `popularity`, `runtime`, `status`, `original_language`, `overview`)
2. **credits** (`id`, `cast_data`, `crew_data`)
3. **keywords** (`id`, `keywords`)
4. **links** (`movie_id`, `imdb_id`, `tmdb_id`)
5. **links_small** (`movie_id`, `imdb_id`, `tmdb_id`)
6. **ratings** (`id`, `user_id`, `movie_id`, `rating`, `timestamp`)
7. **ratings_small** (`id`, `user_id`, `movie_id`, `rating`, `timestamp`)

#### Relationship Sets

The main foreign key associations and business logic are as follows:

* **movies-credits**: A movie corresponds to a set of cast and crew information (`credits.id` -> `movies.id`).
* **movies-keywords**: A movie corresponds to a set of keywords (`keywords.id` -> `movies.id`).
* **movies-links**: A movie corresponds to one external link record (`links.movie_id` -> `movies.id`).
* **movies-links_small**: A movie corresponds to one simplified external link record (`links_small.movie_id` -> `movies.id`).
* **movies-ratings**: A movie can be rated by multiple users, and a user can rate multiple movies (many-to-many relationship, connected via the `ratings` table).
* **movies-ratings_small**: Same as above, simplified rating data (`ratings_small.movie_id` -> `movies.id`).
* **links-movies**: External links associate to the main movie table via `movie_id`, providing cross-platform identifiers for IMDB and TMDB.

#### Functional Module Design

##### Movie Information Module

1. **Movie Browsing and Search**
    * **Basic Information Display**: Display core information such as movie title, overview, release date, runtime, status, etc.
    * **Classification and Filtering**: Support filtering movies by genre (genres), original language (original_language), release date, etc.
    * **Popularity and Ratings**: Display movie popularity, average rating (vote_average), and number of votes (vote_count).

2. **Movie Details**
    * **Production Information**: View production companies (production_companies), production countries (production_countries), budget and box office revenue and other commercial data.
    * **Cast and Crew**: Obtain cast (cast_data) and crew (crew_data) information via the credits table.
    * **Keyword Tags**: Obtain movie-related keyword tags via the keywords table.

##### Rating and Recommendation Module

1. **User Ratings**
    * **Rating Records**: Record user rating values and timestamps for movies, supporting large-scale rating data storage (ratings full version) and rapid prototype development (ratings_small simplified version).
    * **Rating Analysis**: Calculate average movie ratings based on user rating data to support recommendation algorithms.

2. **Cross-platform Links**
    * **External Identifier Mapping**: Establish mapping between this system's movie IDs and IMDB/TMDB IDs via the links/links_small tables, facilitating cross-platform data association.

##### Data Analysis Module

1. **Revenue Analysis**
    * **Commercial Data Queries**: Use the budget and revenue fields for return on investment analysis.
    * **Trend Analysis**: Query box office trends over time using the release_date index.

2. **Content Analysis**
    * **Genre Distribution**: Analyze movie genre distribution via the genres (JSONB) field.
    * **Language Distribution**: Analyze movie language composition via the original_language index.
    * **Keyword Analysis**: Mine movie theme trends via keyword data in the keywords table.

---

### Table Overview

| Table Name | Records | Description |
|------|--------|------|
| movies | 45,433 | Main movie table, stores basic movie information |
| credits | 45,432 | Movie cast and crew information |
| keywords | 45,432 | Movie keywords |
| links | 45,843 | Movie external links (full version) |
| links_small | 9,125 | Movie external links (simplified version) |
| ratings | 26,024,289 | User ratings (full version) |
| ratings_small | 100,004 | User ratings (simplified version) |

### movies (Main Movie Table)

| Field Name | Type | Nullable | Description |
|--------|------|------|------|
| id | integer | NO | Movie ID (primary key) |
| adult | boolean | YES | Whether it is adult content |
| belongs_to_collection | jsonb | YES | Belongs to series/collection info |
| budget | numeric | YES | Budget (0 values converted to NULL) |
| genres | jsonb | YES | Movie genre list |
| homepage | text | YES | Movie homepage URL |
| imdb_id | text | YES | IMDB ID |
| original_language | text | YES | Original language |
| original_title | text | YES | Original title |
| overview | text | YES | Movie overview |
| popularity | numeric | YES | Popularity |
| poster_path | text | YES | Poster image path |
| production_companies | jsonb | YES | Production company list |
| production_countries | jsonb | YES | Production country list |
| release_date | date | YES | Release date |
| revenue | numeric | YES | Box office revenue (0 values converted to NULL) |
| runtime | numeric | YES | Movie runtime in minutes (outliers converted to NULL) |
| spoken_languages | jsonb | YES | Spoken language list |
| status | text | YES | Movie status (e.g. Released) |
| tagline | text | YES | Movie tagline |
| title | text | YES | Movie title |
| video | boolean | YES | Whether it is video |
| vote_average | numeric | YES | Average rating |
| vote_count | integer | YES | Number of votes |

**Indexes:**
- `movies_pkey` - Primary key index (id)
- `idx_movies_title` - Title index
- `idx_movies_release_date` - Release date index
- `idx_movies_original_language` - Original language index
- `idx_movies_status` - Status index

### credits (Cast and Crew Table)

| Field Name | Type | Nullable | Description |
|--------|------|------|------|
| id | integer | NO | Movie ID (primary key, references movies.id) |
| cast_data | jsonb | YES | Cast information (JSON array, empty values converted to `[]`) |
| crew_data | jsonb | YES | Crew information (JSON array, empty values converted to `[]`) |

**Indexes:**
- `credits_pkey` - Primary key index (id)
- `idx_credits_id` - Movie ID index

### keywords (Keywords Table)

| Field Name | Type | Nullable | Description |
|--------|------|------|------|
| id | integer | NO | Movie ID (primary key, references movies.id) |
| keywords | jsonb | YES | Keyword list (JSON array, empty values converted to `[]`) |

**Indexes:**
- `keywords_pkey` - Primary key index (id)
- `idx_keywords_id` - Movie ID index

### links (External Links Table - Full Version)

| Field Name | Type | Nullable | Description |
|--------|------|------|------|
| movie_id | integer | NO | Movie ID (primary key, references movies.id) |
| imdb_id | text | YES | IMDB ID |
| tmdb_id | integer | YES | TMDB ID (0 values converted to NULL) |

**Indexes:**
- `links_pkey` - Primary key index (movie_id)
- `idx_links_tmdb_id` - TMDB ID index

### links_small (External Links Table - Simplified Version)

| Field Name | Type | Nullable | Description |
|--------|------|------|------|
| movie_id | integer | NO | Movie ID (primary key, references movies.id) |
| imdb_id | text | YES | IMDB ID |
| tmdb_id | integer | YES | TMDB ID (0 values converted to NULL) |

**Indexes:**
- `links_small_pkey` - Primary key index (movie_id)
- `idx_links_small_tmdb_id` - TMDB ID index

### ratings (Ratings Table - Full Version)

| Field Name | Type | Nullable | Description |
|--------|------|------|------|
| id | integer | NO | Auto-increment primary key |
| user_id | integer | YES | User ID |
| movie_id | integer | YES | Movie ID (references movies.id) |
| rating | numeric | YES | Rating value (range 0.5~5.0, invalid ratings deleted) |
| timestamp | bigint | YES | Rating timestamp |

**Indexes:**
- `ratings_pkey` - Primary key index (id)
- `idx_ratings_user_id` - User ID index
- `idx_ratings_movie_id` - Movie ID index

### ratings_small (Ratings Table - Simplified Version)

| Field Name | Type | Nullable | Description |
|--------|------|------|------|
| id | integer | NO | Auto-increment primary key |
| user_id | integer | YES | User ID |
| movie_id | integer | YES | Movie ID (references movies.id) |
| rating | numeric | YES | Rating value (range 0.5~5.0) |
| timestamp | bigint | YES | Rating timestamp |

**Indexes:**
- `ratings_small_pkey` - Primary key index (id)
- `idx_ratings_small_user_id` - User ID index
- `idx_ratings_small_movie_id` - Movie ID index

----
Last updated: 26.4.22
