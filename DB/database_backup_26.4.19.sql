/*
 Navicat Premium Dump SQL

 Source Server         : postgres
 Source Server Type    : PostgreSQL

 Date: 19/04/2026 02:22:19
*/


-- ----------------------------
-- Sequence structure for ratings_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."ratings_id_seq";
CREATE SEQUENCE "public"."ratings_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for ratings_small_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."ratings_small_id_seq";
CREATE SEQUENCE "public"."ratings_small_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Table structure for credits
-- ----------------------------
DROP TABLE IF EXISTS "public"."credits";
CREATE TABLE "public"."credits" (
  "id" int4 NOT NULL,
  "cast_data" jsonb,
  "crew_data" jsonb
)
;

-- ----------------------------
-- Table structure for keywords
-- ----------------------------
DROP TABLE IF EXISTS "public"."keywords";
CREATE TABLE "public"."keywords" (
  "id" int4 NOT NULL,
  "keywords" jsonb
)
;

-- ----------------------------
-- Table structure for links
-- ----------------------------
DROP TABLE IF EXISTS "public"."links";
CREATE TABLE "public"."links" (
  "movie_id" int4 NOT NULL,
  "imdb_id" text COLLATE "pg_catalog"."default",
  "tmdb_id" int4
)
;

-- ----------------------------
-- Table structure for links_small
-- ----------------------------
DROP TABLE IF EXISTS "public"."links_small";
CREATE TABLE "public"."links_small" (
  "movie_id" int4 NOT NULL,
  "imdb_id" text COLLATE "pg_catalog"."default",
  "tmdb_id" int4
)
;

-- ----------------------------
-- Table structure for movies
-- ----------------------------
DROP TABLE IF EXISTS "public"."movies";
CREATE TABLE "public"."movies" (
  "id" int4 NOT NULL,
  "adult" bool,
  "belongs_to_collection" jsonb,
  "budget" numeric,
  "genres" jsonb,
  "homepage" text COLLATE "pg_catalog"."default",
  "imdb_id" text COLLATE "pg_catalog"."default",
  "original_language" text COLLATE "pg_catalog"."default",
  "original_title" text COLLATE "pg_catalog"."default",
  "overview" text COLLATE "pg_catalog"."default",
  "popularity" numeric,
  "poster_path" text COLLATE "pg_catalog"."default",
  "production_companies" jsonb,
  "production_countries" jsonb,
  "release_date" date,
  "revenue" numeric,
  "runtime" numeric,
  "spoken_languages" jsonb,
  "status" text COLLATE "pg_catalog"."default",
  "tagline" text COLLATE "pg_catalog"."default",
  "title" text COLLATE "pg_catalog"."default",
  "video" bool,
  "vote_average" numeric,
  "vote_count" int4
)
;

-- ----------------------------
-- Table structure for ratings
-- ----------------------------
DROP TABLE IF EXISTS "public"."ratings";
CREATE TABLE "public"."ratings" (
  "id" int4 NOT NULL DEFAULT nextval('ratings_id_seq'::regclass),
  "user_id" int4,
  "movie_id" int4,
  "rating" numeric,
  "timestamp" int8
)
;

-- ----------------------------
-- Table structure for ratings_small
-- ----------------------------
DROP TABLE IF EXISTS "public"."ratings_small";
CREATE TABLE "public"."ratings_small" (
  "id" int4 NOT NULL DEFAULT nextval('ratings_small_id_seq'::regclass),
  "user_id" int4,
  "movie_id" int4,
  "rating" numeric,
  "timestamp" int8
)
;

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."ratings_id_seq"
OWNED BY "public"."ratings"."id";
SELECT setval('"public"."ratings_id_seq"', 26024289, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."ratings_small_id_seq"
OWNED BY "public"."ratings_small"."id";
SELECT setval('"public"."ratings_small_id_seq"', 100004, true);

-- ----------------------------
-- Indexes structure for table credits
-- ----------------------------
CREATE INDEX "idx_credits_id" ON "public"."credits" USING btree (
  "id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table credits
-- ----------------------------
ALTER TABLE "public"."credits" ADD CONSTRAINT "credits_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table keywords
-- ----------------------------
CREATE INDEX "idx_keywords_id" ON "public"."keywords" USING btree (
  "id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table keywords
-- ----------------------------
ALTER TABLE "public"."keywords" ADD CONSTRAINT "keywords_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table links
-- ----------------------------
CREATE INDEX "idx_links_tmdb_id" ON "public"."links" USING btree (
  "tmdb_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table links
-- ----------------------------
ALTER TABLE "public"."links" ADD CONSTRAINT "links_pkey" PRIMARY KEY ("movie_id");

-- ----------------------------
-- Indexes structure for table links_small
-- ----------------------------
CREATE INDEX "idx_links_small_tmdb_id" ON "public"."links_small" USING btree (
  "tmdb_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table links_small
-- ----------------------------
ALTER TABLE "public"."links_small" ADD CONSTRAINT "links_small_pkey" PRIMARY KEY ("movie_id");

-- ----------------------------
-- Indexes structure for table movies
-- ----------------------------
CREATE INDEX "idx_movies_original_language" ON "public"."movies" USING btree (
  "original_language" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_movies_release_date" ON "public"."movies" USING btree (
  "release_date" "pg_catalog"."date_ops" ASC NULLS LAST
);
CREATE INDEX "idx_movies_status" ON "public"."movies" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_movies_title" ON "public"."movies" USING btree (
  "title" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table movies
-- ----------------------------
ALTER TABLE "public"."movies" ADD CONSTRAINT "movies_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table ratings
-- ----------------------------
CREATE INDEX "idx_ratings_movie_id" ON "public"."ratings" USING btree (
  "movie_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "idx_ratings_user_id" ON "public"."ratings" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table ratings
-- ----------------------------
ALTER TABLE "public"."ratings" ADD CONSTRAINT "ratings_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table ratings_small
-- ----------------------------
CREATE INDEX "idx_ratings_small_movie_id" ON "public"."ratings_small" USING btree (
  "movie_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "idx_ratings_small_user_id" ON "public"."ratings_small" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table ratings_small
-- ----------------------------
ALTER TABLE "public"."ratings_small" ADD CONSTRAINT "ratings_small_pkey" PRIMARY KEY ("id");
