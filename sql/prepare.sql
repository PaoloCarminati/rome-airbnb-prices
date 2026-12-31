-- From the original file to one clean table, without any information about the hosts.
-- The columns are named one by one: anything not written here is never loaded.

-- Distance in km between two points on Earth (haversine formula).
CREATE OR REPLACE MACRO km(lat1, lon1, lat2, lon2) AS
    2 * 6371 * asin(sqrt(
        sin(radians(lat2 - lat1) / 2) ^ 2
        + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lon2 - lon1) / 2) ^ 2
    ));

CREATE OR REPLACE TEMP TABLE quotes AS
SELECT
    replace(replace(price, '$', ''), ',', '')::DOUBLE           AS price,
    price_quote_raw::JSON -> 'quote' ->> 'currency'             AS currency,
    price_quote_checkin_date::DATE                              AS checkin,
    date_diff('day', price_quote_checkin_date::DATE,
                     price_quote_checkout_date::DATE)           AS nights,
    room_type,
    neighbourhood_cleansed                                      AS neighbourhood,
    accommodates::BIGINT                                        AS guests,
    bedrooms::DOUBLE                                            AS bedrooms,
    beds::DOUBLE                                                AS beds,
    CASE WHEN bathrooms_text ILIKE '%half%' THEN 0.5
         ELSE try_cast(regexp_extract(bathrooms_text, '[0-9.]+') AS DOUBLE)
    END                                                         AS bathrooms,
    bathrooms_text ILIKE '%shared%'                             AS shared_bathroom,
    latitude::DOUBLE                                            AS lat,
    longitude::DOUBLE                                           AS lon,
    review_scores_rating::DOUBLE                                AS rating,
    number_of_reviews::BIGINT                                   AS reviews,
    len(amenities::JSON::VARCHAR[])                             AS amenities,
    amenities ILIKE '%air conditioning%'                        AS air_conditioning,
    amenities ILIKE '%elevator%'                                AS elevator,
    -- "Pool table" and "Pool view" are not pools
    len(list_filter(amenities::JSON::VARCHAR[], lambda a:
        regexp_matches(a, '\bpool\b', 'i')
        AND NOT regexp_matches(a, 'pool (table|view)', 'i'))) > 0 AS pool,
    amenities ILIKE '%hot tub%'                                 AS hot_tub
FROM read_csv($file, header = true, all_varchar = true, quote = '"', escape = '"');

-- How many listings are left after each choice.
CREATE OR REPLACE TABLE selection AS
WITH steps AS (
    SELECT
        coalesce(price IS NOT NULL AND currency = 'EUR', false)             AS s1,
        s1 AND room_type IN ('Entire home/apt', 'Private room')            AS s2,
        s2 AND checkin BETWEEN $first_checkin::DATE AND $last_checkin::DATE AS s3,
        s3 AND nights BETWEEN 1 AND $max_nights                            AS s4,
        s4 AND price BETWEEN $min_price AND $max_price                     AS s5
    FROM quotes
)
SELECT unnest([1, 2, 3, 4, 5, 6]) AS step,
       unnest(['All listings', 'With a price in euros', 'Entire homes and private rooms',
               'Arrival in the selected period', 'Short stays', 'Price within the limits']) AS choice,
       unnest([count(*), count(*) FILTER (s1), count(*) FILTER (s2), count(*) FILTER (s3),
               count(*) FILTER (s4), count(*) FILTER (s5)]) AS listings
FROM steps;

-- Position is turned into distances. The coordinates themselves are not kept.
CREATE OR REPLACE TABLE listings AS
SELECT
    price, room_type, neighbourhood, guests, bedrooms, beds, bathrooms, shared_bathroom,
    round(km(lat, lon, 41.8902, 12.4922), 2) AS km_colosseum,
    round(km(lat, lon, 41.9022, 12.4567), 2) AS km_vatican,
    round(km(lat, lon, 41.9009, 12.4833), 2) AS km_trevi,
    round(km(lat, lon, 41.9010, 12.5018), 2) AS km_termini,
    rating, reviews, amenities, air_conditioning, elevator, pool, hot_tub,
    nights,
    month(checkin)               AS checkin_month,
    isodow(checkin) IN (5, 6)    AS weekend,
    dense_rank() OVER (ORDER BY round(lat, 3), round(lon, 3)) AS area_id
FROM quotes
WHERE currency = 'EUR'
  AND room_type IN ('Entire home/apt', 'Private room')
  AND checkin BETWEEN $first_checkin::DATE AND $last_checkin::DATE
  AND nights BETWEEN 1 AND $max_nights
  AND price BETWEEN $min_price AND $max_price
ORDER BY ALL;  -- fixed order: the results are the same at every run
