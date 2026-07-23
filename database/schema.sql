-- ============================================================
--  AI Based Soil Nutrient Analysis and Fertilizer Recommendation System
--  MySQL Schema  (schema.sql)
-- ============================================================
--
--  Import:
--      mysql -u root -p < database/schema.sql
--
--  Contents
--  --------
--   1. users                        farmer accounts (bcrypt hashes)
--   2. farms                        optional farm records
--   3. Reference / master tables    agronomic data (seeded below)
--   4. prediction_history           one row per analysis
--   5. analysis_nutrient_results    one row per nutrient per analysis
--   6. fertilizer_recommendations   one row per recommended fertilizer
--   7. ml_retraining_dataset        flat, exportable ML dataset
--
--  All agronomic reference values below are copied verbatim from the
--  original project dump. No scientific value has been altered.
-- ============================================================

CREATE DATABASE IF NOT EXISTS `soil_nutrient_system`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `soil_nutrient_system`;

SET FOREIGN_KEY_CHECKS = 0;

-- ============================================================
-- 1. USERS
-- ============================================================

DROP TABLE IF EXISTS `users`;
CREATE TABLE `users` (
  `user_id`        int unsigned NOT NULL AUTO_INCREMENT,
  `full_name`      varchar(100) NOT NULL,
  `email`          varchar(255) NOT NULL,
  `phone`          varchar(20)  DEFAULT NULL,
  `password_hash`  varchar(255) NOT NULL,
  `account_status` enum('active','inactive','suspended') NOT NULL DEFAULT 'active',
  `created_at`     timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`     timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `uq_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 2. FARMS  (optional; an analysis may reference a farm)
-- ============================================================

DROP TABLE IF EXISTS `farms`;
CREATE TABLE `farms` (
  `farm_id`         int unsigned NOT NULL AUTO_INCREMENT,
  `user_id`         int unsigned NOT NULL,
  `farm_name`       varchar(100) NOT NULL,
  `village`         varchar(100) DEFAULT NULL,
  `district`        varchar(100) DEFAULT NULL,
  `state`           varchar(100) DEFAULT NULL,
  `latitude`        decimal(9,6) DEFAULT NULL,
  `longitude`       decimal(9,6) DEFAULT NULL,
  `total_land_area` decimal(10,4) DEFAULT NULL,
  `land_unit`       varchar(20)  DEFAULT NULL,
  `soil_type`       varchar(50)  DEFAULT NULL,
  `created_at`      timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`      timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`farm_id`),
  KEY `idx_farms_user_id` (`user_id`),
  CONSTRAINT `fk_farms_user` FOREIGN KEY (`user_id`)
    REFERENCES `users` (`user_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 3. REFERENCE / MASTER TABLES
-- ------------------------------------------------------------
--  The backend loads these at startup when REFERENCE_SOURCE is
--  'mysql' or 'auto'. Identical data also ships as CSV in
--  backend/data/ for offline use.
-- ============================================================

DROP TABLE IF EXISTS `fertilizer_composition`;
CREATE TABLE `fertilizer_composition` (
  `fertilizer_id`       int unsigned NOT NULL AUTO_INCREMENT,
  `fertilizer_name`     varchar(30) NOT NULL,
  `fertilizer_grade`    varchar(20) NOT NULL,
  `nitrogen_percent`    decimal(5,2) NOT NULL,
  `phosphorus_percent`  decimal(5,2) NOT NULL,
  `potassium_percent`   decimal(5,2) NOT NULL,
  PRIMARY KEY (`fertilizer_id`),
  UNIQUE KEY `uq_fertilizer_name` (`fertilizer_name`),
  UNIQUE KEY `uq_fertilizer_grade` (`fertilizer_grade`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `fertilizer_composition` VALUES (1,'MOP','0-0-60',0.00,0.00,60.00),(2,'DAP','18-46-0',18.00,46.00,0.00),(3,'Urea','46-0-0',46.00,0.00,0.00),(4,'SSP','0-16-0',0.00,16.00,0.00),(5,'0-20-20','0-20-20',0.00,20.00,20.00),(6,'0-40-40','0-40-40',0.00,40.00,40.00),(7,'15-15-15','15-15-15',15.00,15.00,15.00),(8,'20-10-10','20-10-10',20.00,10.00,10.00),(9,'20-10-20','20-10-20',20.00,10.00,20.00),(10,'20-15-15','20-15-15',20.00,15.00,15.00),(11,'20-20-20','20-20-20',20.00,20.00,20.00),(12,'20-30-20','20-30-20',20.00,30.00,20.00),(13,'20-40-20','20-40-20',20.00,40.00,20.00),(14,'25-10-15','25-10-15',25.00,10.00,15.00),(15,'30-10-20','30-10-20',30.00,10.00,20.00),(16,'30-15-15','30-15-15',30.00,15.00,15.00),(17,'30-20-20','30-20-20',30.00,20.00,20.00),(18,'40-20-20','40-20-20',40.00,20.00,20.00),(19,'40-30-40','40-30-40',40.00,30.00,40.00),(20,'60-40-60','60-40-60',60.00,40.00,60.00);

DROP TABLE IF EXISTS `crop_fertilizer_doses`;
CREATE TABLE `crop_fertilizer_doses` (
  `dose_id`         int unsigned NOT NULL AUTO_INCREMENT,
  `crop_name`       varchar(30) NOT NULL,
  `fertilizer_name` varchar(30) NOT NULL,
  `dose_min_kg_ha`  decimal(6,2) NOT NULL,
  `dose_max_kg_ha`  decimal(6,2) NOT NULL,
  `unit`            varchar(10) NOT NULL DEFAULT 'kg/ha',
  PRIMARY KEY (`dose_id`),
  UNIQUE KEY `uq_crop_fertilizer` (`crop_name`,`fertilizer_name`),
  KEY `fk_dose_fertilizer` (`fertilizer_name`),
  KEY `idx_cfd_crop_name` (`crop_name`),
  CONSTRAINT `fk_dose_fertilizer` FOREIGN KEY (`fertilizer_name`)
    REFERENCES `fertilizer_composition` (`fertilizer_name`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `crop_fertilizer_doses` VALUES (1,'Arhar','Urea',1.00,1.00,'kg/ha'),(2,'Arhar','DAP',109.00,109.00,'kg/ha'),(3,'Arhar','MOP',33.00,33.00,'kg/ha'),(4,'Bajra','Urea',140.00,140.00,'kg/ha'),(5,'Bajra','DAP',87.00,87.00,'kg/ha'),(6,'Bajra','MOP',67.00,67.00,'kg/ha'),(7,'Barley','Urea',105.00,105.00,'kg/ha'),(8,'Barley','DAP',65.00,65.00,'kg/ha'),(9,'Barley','MOP',33.00,33.00,'kg/ha'),(10,'Coriander','Urea',105.00,105.00,'kg/ha'),(11,'Coriander','DAP',65.00,65.00,'kg/ha'),(12,'Coriander','MOP',50.00,50.00,'kg/ha'),(13,'Cotton','Urea',210.00,210.00,'kg/ha'),(14,'Cotton','DAP',130.00,130.00,'kg/ha'),(15,'Cotton','MOP',100.00,100.00,'kg/ha'),(16,'Dry Chillies','Urea',210.00,210.00,'kg/ha'),(17,'Dry Chillies','DAP',130.00,130.00,'kg/ha'),(18,'Dry Chillies','MOP',100.00,100.00,'kg/ha'),(19,'Garlic','Urea',175.00,175.00,'kg/ha'),(20,'Garlic','DAP',109.00,109.00,'kg/ha'),(21,'Garlic','MOP',83.00,83.00,'kg/ha'),(22,'Ginger','Urea',121.00,121.00,'kg/ha'),(23,'Ginger','DAP',109.00,109.00,'kg/ha'),(24,'Ginger','MOP',83.00,83.00,'kg/ha'),(25,'Gram','Urea',9.00,9.00,'kg/ha'),(26,'Gram','DAP',87.00,87.00,'kg/ha'),(27,'Gram','MOP',33.00,33.00,'kg/ha'),(28,'Groundnut','Urea',12.00,12.00,'kg/ha'),(29,'Groundnut','DAP',109.00,109.00,'kg/ha'),(30,'Groundnut','MOP',42.00,42.00,'kg/ha'),(31,'Jowar','Urea',140.00,140.00,'kg/ha'),(32,'Jowar','DAP',87.00,87.00,'kg/ha'),(33,'Jowar','MOP',67.00,67.00,'kg/ha'),(34,'Linseed','Urea',70.00,70.00,'kg/ha'),(35,'Linseed','DAP',43.00,43.00,'kg/ha'),(36,'Linseed','MOP',33.00,33.00,'kg/ha'),(37,'Maize (Grain)','Urea',210.00,210.00,'kg/ha'),(38,'Maize (Grain)','DAP',130.00,130.00,'kg/ha'),(39,'Maize (Grain)','MOP',100.00,100.00,'kg/ha'),(40,'Maize (Fodder)','Urea',140.00,140.00,'kg/ha'),(41,'Maize (Fodder)','DAP',87.00,87.00,'kg/ha'),(42,'Maize (Fodder)','MOP',33.00,33.00,'kg/ha'),(43,'Masoor','Urea',9.00,9.00,'kg/ha'),(44,'Masoor','DAP',87.00,87.00,'kg/ha'),(45,'Masoor','MOP',33.00,33.00,'kg/ha'),(46,'Moong','Urea',9.00,9.00,'kg/ha'),(47,'Moong','DAP',87.00,87.00,'kg/ha'),(48,'Moong','MOP',33.00,33.00,'kg/ha'),(49,'Onion','Urea',175.00,175.00,'kg/ha'),(50,'Onion','DAP',109.00,109.00,'kg/ha'),(51,'Onion','MOP',83.00,83.00,'kg/ha'),(52,'Peas & Beans','Urea',9.00,9.00,'kg/ha'),(53,'Peas & Beans','DAP',87.00,87.00,'kg/ha'),(54,'Peas & Beans','MOP',33.00,33.00,'kg/ha'),(55,'Potato','Urea',241.00,241.00,'kg/ha'),(56,'Potato','DAP',217.00,217.00,'kg/ha'),(57,'Potato','MOP',167.00,167.00,'kg/ha'),(58,'Ragi','Urea',105.00,105.00,'kg/ha'),(59,'Ragi','DAP',65.00,65.00,'kg/ha'),(60,'Ragi','MOP',50.00,50.00,'kg/ha'),(61,'Rice','Urea',210.00,210.00,'kg/ha'),(62,'Rice','DAP',130.00,130.00,'kg/ha'),(63,'Rice','MOP',100.00,100.00,'kg/ha'),(64,'Safflower','Urea',53.00,53.00,'kg/ha'),(65,'Safflower','DAP',87.00,87.00,'kg/ha'),(66,'Safflower','MOP',33.00,33.00,'kg/ha'),(67,'Sugarcane','Urea',458.00,458.00,'kg/ha'),(68,'Sugarcane','DAP',217.00,217.00,'kg/ha'),(69,'Sugarcane','MOP',167.00,167.00,'kg/ha'),(70,'Sunflower','Urea',79.00,79.00,'kg/ha'),(71,'Sunflower','DAP',130.00,130.00,'kg/ha'),(72,'Sunflower','MOP',67.00,67.00,'kg/ha'),(73,'Turmeric','Urea',210.00,210.00,'kg/ha'),(74,'Turmeric','DAP',130.00,130.00,'kg/ha'),(75,'Turmeric','MOP',100.00,100.00,'kg/ha'),(76,'Urad','Urea',9.00,9.00,'kg/ha'),(77,'Urad','DAP',87.00,87.00,'kg/ha'),(78,'Urad','MOP',33.00,33.00,'kg/ha'),(79,'Wheat','Urea',210.00,210.00,'kg/ha'),(80,'Wheat','DAP',130.00,130.00,'kg/ha'),(81,'Wheat','MOP',67.00,67.00,'kg/ha');

DROP TABLE IF EXISTS `crop_npk_requirements`;
CREATE TABLE `crop_npk_requirements` (
  `requirement_id` int unsigned NOT NULL AUTO_INCREMENT,
  `crop_name`      varchar(30) NOT NULL,
  `ml_output`      varchar(20) NOT NULL,
  `nitrogen_min`   decimal(6,2) NOT NULL,
  `nitrogen_max`   decimal(6,2) NOT NULL,
  `p2o5_min`       decimal(6,2) NOT NULL,
  `p2o5_max`       decimal(6,2) NOT NULL,
  `k2o_min`        decimal(6,2) NOT NULL,
  `k2o_max`        decimal(6,2) NOT NULL,
  `unit`           varchar(10) NOT NULL DEFAULT 'kg/ha',
  PRIMARY KEY (`requirement_id`),
  UNIQUE KEY `uq_crop_npk_crop_name` (`crop_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `crop_npk_requirements` VALUES (1,'Arhar','20-50-20',15.00,25.00,45.00,55.00,15.00,25.00,'kg/ha'),(2,'Bajra','80-40-40',70.00,90.00,35.00,45.00,35.00,45.00,'kg/ha'),(3,'Barley','60-30-20',55.00,65.00,25.00,35.00,15.00,25.00,'kg/ha'),(4,'Coriander','60-30-30',55.00,65.00,25.00,35.00,25.00,35.00,'kg/ha'),(5,'Cotton','120-60-60',110.00,130.00,55.00,65.00,55.00,65.00,'kg/ha'),(6,'Dry Chillies','120-60-60',110.00,130.00,55.00,65.00,55.00,65.00,'kg/ha'),(7,'Garlic','100-50-50',90.00,110.00,45.00,55.00,45.00,55.00,'kg/ha'),(8,'Ginger','75-50-50',65.00,85.00,45.00,55.00,45.00,55.00,'kg/ha'),(9,'Gram','20-40-20',15.00,25.00,35.00,45.00,15.00,25.00,'kg/ha'),(10,'Groundnut','25-50-25',20.00,30.00,45.00,55.00,20.00,30.00,'kg/ha'),(11,'Jowar','80-40-40',70.00,90.00,35.00,45.00,35.00,45.00,'kg/ha'),(12,'Linseed','40-20-20',35.00,45.00,15.00,25.00,15.00,25.00,'kg/ha'),(13,'Maize (Grain)','120-60-60',110.00,130.00,55.00,65.00,55.00,65.00,'kg/ha'),(14,'Maize (Fodder)','80-40-20',70.00,90.00,35.00,45.00,15.00,25.00,'kg/ha'),(15,'Masoor','20-40-20',15.00,25.00,35.00,45.00,15.00,25.00,'kg/ha'),(16,'Moong','20-40-20',15.00,25.00,35.00,45.00,15.00,25.00,'kg/ha'),(17,'Onion','100-50-50',90.00,110.00,45.00,55.00,45.00,55.00,'kg/ha'),(18,'Peas & Beans','20-40-20',15.00,25.00,35.00,45.00,15.00,25.00,'kg/ha'),(19,'Potato','150-100-100',140.00,160.00,90.00,110.00,90.00,110.00,'kg/ha'),(20,'Ragi','60-30-30',55.00,65.00,25.00,35.00,25.00,35.00,'kg/ha'),(21,'Rice','120-60-60',110.00,130.00,55.00,65.00,55.00,65.00,'kg/ha'),(22,'Safflower','40-40-20',35.00,45.00,35.00,45.00,15.00,25.00,'kg/ha'),(23,'Sugarcane','250-100-100',240.00,260.00,90.00,110.00,90.00,110.00,'kg/ha'),(24,'Sunflower','60-60-40',55.00,65.00,55.00,65.00,35.00,45.00,'kg/ha'),(25,'Turmeric','120-60-60',110.00,130.00,55.00,65.00,55.00,65.00,'kg/ha'),(26,'Urad','20-40-20',15.00,25.00,35.00,45.00,15.00,25.00,'kg/ha'),(27,'Wheat','120-60-40',110.00,130.00,55.00,65.00,35.00,45.00,'kg/ha');

DROP TABLE IF EXISTS `ml_output_types`;
CREATE TABLE `ml_output_types` (
  `id`          int unsigned NOT NULL AUTO_INCREMENT,
  `ml_output`   varchar(30) NOT NULL,
  `output_type` varchar(30) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_ml_output` (`ml_output`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `ml_output_types` VALUES (1,'Urea','Physical Fertilizer'),(2,'DAP','Physical Fertilizer'),(3,'MOP','Physical Fertilizer'),(4,'SSP','Physical Fertilizer'),(5,'15-15-15','Physical Fertilizer'),(6,'20-10-10','Physical Fertilizer'),(7,'20-10-20','Physical Fertilizer'),(8,'20-15-15','Physical Fertilizer'),(9,'20-20-20','Physical Fertilizer'),(10,'20-30-20','Physical Fertilizer'),(11,'20-40-20','Physical Fertilizer'),(12,'25-10-15','Physical Fertilizer'),(13,'30-10-20','Physical Fertilizer'),(14,'30-15-15','Physical Fertilizer'),(15,'30-20-20','Physical Fertilizer'),(16,'40-20-20','Physical Fertilizer'),(17,'40-30-40','Physical Fertilizer'),(18,'0-20-20','Physical Fertilizer'),(19,'0-40-40','Physical Fertilizer'),(20,'60-40-60','Nutrient Dose'),(21,'100-50-50','Nutrient Dose'),(22,'120-60-60','Nutrient Dose');

DROP TABLE IF EXISTS `organic_alternatives`;
CREATE TABLE `organic_alternatives` (
  `alternative_id`      int unsigned NOT NULL AUTO_INCREMENT,
  `chemical_fertilizer` varchar(40) NOT NULL,
  `chemical_npk_grade`  varchar(15) NOT NULL,
  `organic_alternative` varchar(120) NOT NULL,
  PRIMARY KEY (`alternative_id`),
  KEY `idx_oa_chemical_fertilizer` (`chemical_fertilizer`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `organic_alternatives` VALUES (1,'Urea','46-0-0','Neem Cake'),(2,'Urea','46-0-0','Vermicompost'),(3,'Urea','46-0-0','Poultry Manure'),(4,'Urea','46-0-0','Azospirillum / Azotobacter Biofertilizer'),(5,'DAP','18-46-0','Bone Meal'),(6,'DAP','18-46-0','Rock Phosphate'),(7,'DAP','18-46-0','PSB (Phosphate Solubilizing Bacteria) Biofertilizer'),(8,'MOP','0-0-60','Wood Ash'),(9,'MOP','0-0-60','Potassium Mobilizing Biofertilizer (Frateuria aurantia)'),(10,'MOP','0-0-60','Farmyard Manure (FYM)'),(11,'SSP','0-16-0','Bone Meal'),(12,'SSP','0-16-0','Rock Phosphate'),(13,'NPK 10-26-26','10-26-26','Bone Meal + Wood Ash Combination'),(14,'NPK 12-32-16','12-32-16','Bone Meal + Compost + Wood Ash Combination'),(15,'NPK 14-35-14','14-35-14','Bone Meal + Oil Cake + Wood Ash Combination'),(16,'NPK 17-17-17','17-17-17','Well-decomposed FYM / Compost'),(17,'NPK 17-17-17','17-17-17','Vermicompost + Oil Cake Combination'),(18,'NPK 19-19-19','19-19-19','Vermicompost + FYM Combination'),(19,'NPK 15-15-15','15-15-15','Well-decomposed FYM / Compost'),(20,'NPK 20-20-0','20-20-0','Oil Cake + Bone Meal Combination'),(21,'NPK 28-28-0','28-28-0','Oil Cake + Bone Meal Combination'),(22,'NPK 16-20-0','16-20-0','Oil Cake + Bone Meal Combination'),(23,'Ammonium Sulphate','21-0-0','Mustard / Rapeseed Cake'),(24,'Ammonium Sulphate','21-0-0','Poultry Manure'),(25,'Sulphate of Potash (SOP)','0-0-50','Wood Ash'),(26,'Calcium Ammonium Nitrate (CAN)','26-0-0','Neem Cake'),(27,'Muriate of Potash (Straight K)','0-0-60','NO_ORGANIC_MATCH');

DROP TABLE IF EXISTS `land_unit_conversions`;
CREATE TABLE `land_unit_conversions` (
  `conversion_id`     int unsigned NOT NULL AUTO_INCREMENT,
  `unit_name`         varchar(30) NOT NULL,
  `unit_symbol`       varchar(10) NOT NULL,
  `to_hectare_factor` decimal(15,11) NOT NULL,
  PRIMARY KEY (`conversion_id`),
  UNIQUE KEY `uq_unit_name` (`unit_name`),
  UNIQUE KEY `uq_unit_symbol` (`unit_symbol`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `land_unit_conversions` VALUES (1,'Hectare','ha',1.00000000000),(2,'Acre','acre',0.40468564224),(3,'Square Meter','m²',0.00010000000);

-- ============================================================
-- 4. PREDICTION HISTORY  (one row per completed analysis)
-- ------------------------------------------------------------
--  Stores the exact farmer inputs plus internal ML detail.
--  Internal columns are stored for project analysis only and are
--  never returned by the farmer-facing API responses.
-- ============================================================

DROP TABLE IF EXISTS `prediction_history`;
CREATE TABLE `prediction_history` (
  `prediction_id`               bigint unsigned NOT NULL AUTO_INCREMENT,
  `user_id`                     int unsigned NOT NULL,
  `farm_id`                     int unsigned DEFAULT NULL,

  -- ----- exact farmer inputs -----
  `crop_name`                   varchar(30)   NOT NULL,
  `soil_type`                   varchar(50)   NOT NULL,
  `nitrogen`                    decimal(7,2)  NOT NULL,
  `phosphorus`                  decimal(7,2)  NOT NULL,
  `potassium`                   decimal(7,2)  NOT NULL,
  `temperature`                 decimal(6,2)  NOT NULL,
  `humidity`                    decimal(6,2)  NOT NULL,
  `soil_moisture`               decimal(6,2)  NOT NULL,
  `land_size`                   decimal(10,4) NOT NULL,
  `land_unit`                   varchar(20)   NOT NULL,
  `converted_land_area_hectare` decimal(12,6) DEFAULT NULL,

  -- ----- internal ML detail (never shown to farmers) -----
  `random_forest_prediction`    varchar(30)   DEFAULT NULL,
  `catboost_prediction`         varchar(30)   DEFAULT NULL,
  `final_prediction`            varchar(30)   NOT NULL,
  `rf_confidence`               decimal(6,4)  DEFAULT NULL,
  `catboost_confidence`         decimal(6,4)  DEFAULT NULL,
  `model_decision`              varchar(40)   DEFAULT NULL,
  `recommendation_route`        varchar(20)   DEFAULT NULL,
  `dss_score`                   decimal(12,4) DEFAULT NULL,

  -- ----- nutrient status snapshot (fast history listing) -----
  `nitrogen_status`             varchar(15)   DEFAULT NULL,
  `phosphorus_status`           varchar(15)   DEFAULT NULL,
  `potassium_status`            varchar(15)   DEFAULT NULL,

  `created_at`                  timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY (`prediction_id`),
  KEY `idx_ph_user_created` (`user_id`,`created_at`),
  KEY `idx_ph_farm` (`farm_id`),
  CONSTRAINT `fk_ph_user` FOREIGN KEY (`user_id`)
    REFERENCES `users` (`user_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_ph_farm` FOREIGN KEY (`farm_id`)
    REFERENCES `farms` (`farm_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 5. ANALYSIS NUTRIENT RESULTS  (3 rows per analysis: N, P, K)
-- ============================================================

DROP TABLE IF EXISTS `analysis_nutrient_results`;
CREATE TABLE `analysis_nutrient_results` (
  `nutrient_result_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `prediction_id`      bigint unsigned NOT NULL,
  `nutrient`           varchar(20)  NOT NULL,
  `status`             varchar(15)  NOT NULL,
  `current_value`      decimal(7,2) DEFAULT NULL,
  `required_value`     decimal(7,2) DEFAULT NULL,
  `message`            varchar(120) DEFAULT NULL,
  `display_order`      tinyint unsigned NOT NULL DEFAULT 0,
  PRIMARY KEY (`nutrient_result_id`),
  UNIQUE KEY `uq_anr_prediction_nutrient` (`prediction_id`,`nutrient`),
  CONSTRAINT `fk_anr_prediction` FOREIGN KEY (`prediction_id`)
    REFERENCES `prediction_history` (`prediction_id`)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 6. FERTILIZER RECOMMENDATIONS  (0..n rows per nutrient result)
-- ------------------------------------------------------------
--  One analysis can return several fertilizers per nutrient, so
--  recommendations are stored relationally rather than as one
--  opaque string. The numeric min/max are kept alongside the exact
--  display string so saved history renders identically.
-- ============================================================

DROP TABLE IF EXISTS `fertilizer_recommendations`;
CREATE TABLE `fertilizer_recommendations` (
  `recommendation_id`   bigint unsigned NOT NULL AUTO_INCREMENT,
  `nutrient_result_id`  bigint unsigned NOT NULL,
  `prediction_id`       bigint unsigned NOT NULL,
  `fertilizer_name`     varchar(60)   NOT NULL,
  `dose_min_kg`         decimal(12,2) DEFAULT NULL,
  `dose_max_kg`         decimal(12,2) DEFAULT NULL,
  `dose_unit`           varchar(15)   NOT NULL DEFAULT 'kg',
  `dosage_display`      varchar(60)   DEFAULT NULL,
  `organic_alternative` varchar(120)  DEFAULT NULL,
  `display_order`       tinyint unsigned NOT NULL DEFAULT 0,
  PRIMARY KEY (`recommendation_id`),
  KEY `idx_fr_nutrient_result` (`nutrient_result_id`),
  KEY `idx_fr_prediction` (`prediction_id`),
  CONSTRAINT `fk_fr_nutrient_result` FOREIGN KEY (`nutrient_result_id`)
    REFERENCES `analysis_nutrient_results` (`nutrient_result_id`)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_fr_prediction` FOREIGN KEY (`prediction_id`)
    REFERENCES `prediction_history` (`prediction_id`)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 7. ML RETRAINING DATASET
-- ------------------------------------------------------------
--  A deliberately FLAT, ML-ready table: one row per successful
--  analysis, independently exportable to CSV.
--
--  IMPORTANT
--   * Feature values are the EXACT values the farmer submitted.
--     They are never overwritten with normalised, encoded or
--     scaled values.
--   * `final_prediction` stores the internal ML output in its
--     original DECODED label form (e.g. 'Urea', not 21).
--   * `is_verified` defaults to FALSE (0). A model's own output is
--     NOT scientifically verified ground truth. Only rows with
--     genuinely verified labels should be treated as trusted
--     supervised retraining data.
--   * This table does NOT replace prediction_history,
--     analysis_nutrient_results or fertilizer_recommendations,
--     which remain the primary normalised source for detailed
--     nutrient-wise recommendations.
-- ============================================================

DROP TABLE IF EXISTS `ml_retraining_dataset`;
CREATE TABLE `ml_retraining_dataset` (
  `dataset_id`             bigint unsigned NOT NULL AUTO_INCREMENT,
  `prediction_id`          bigint unsigned DEFAULT NULL,
  `user_id`                int unsigned DEFAULT NULL,

  -- ---------- INPUT / FEATURE DATA (raw, exactly as submitted) ----------
  `nitrogen`               decimal(7,2)  NOT NULL,
  `phosphorus`             decimal(7,2)  NOT NULL,
  `potassium`              decimal(7,2)  NOT NULL,
  `temperature`            decimal(6,2)  NOT NULL,
  `humidity`               decimal(6,2)  NOT NULL,
  `soil_moisture`          decimal(6,2)  NOT NULL,
  `soil_type`              varchar(50)   NOT NULL,
  `crop_type`              varchar(30)   NOT NULL,
  `land_size`              decimal(10,4) NOT NULL,
  `land_unit`              varchar(20)   NOT NULL,

  -- ---------- MODEL INFORMATION (decoded labels) ----------
  `final_prediction`         varchar(30) NOT NULL,
  `random_forest_prediction` varchar(30) DEFAULT NULL,
  `catboost_prediction`      varchar(30) DEFAULT NULL,
  `model_decision`           varchar(40) DEFAULT NULL,

  -- ---------- RECOMMENDATION INFORMATION ----------
  -- The comma-separated list keeps every recommended fertilizer;
  -- the JSON column preserves the full nutrient-wise structure.
  `recommended_fertilizers`      varchar(500) DEFAULT NULL,
  `recommended_fertilizers_json` json         DEFAULT NULL,
  `nitrogen_status`        varchar(15) DEFAULT NULL,
  `phosphorus_status`      varchar(15) DEFAULT NULL,
  `potassium_status`       varchar(15) DEFAULT NULL,

  -- ---------- DATASET METADATA ----------
  `is_verified`            tinyint(1) NOT NULL DEFAULT 0,
  `verified_label`         varchar(30)  DEFAULT NULL,
  `verified_by`            varchar(100) DEFAULT NULL,
  `verified_at`            timestamp NULL DEFAULT NULL,
  `created_at`             timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY (`dataset_id`),
  KEY `idx_mrd_prediction` (`prediction_id`),
  KEY `idx_mrd_verified` (`is_verified`),
  KEY `idx_mrd_created` (`created_at`),
  CONSTRAINT `fk_mrd_prediction` FOREIGN KEY (`prediction_id`)
    REFERENCES `prediction_history` (`prediction_id`)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;

-- ============================================================
-- EXPORTING THE RETRAINING DATASET TO CSV
-- ============================================================
--
-- Option A - client-side export (no special privileges needed,
-- recommended):
--
--   mysql -u root -p --batch --raw \
--     -e "SELECT * FROM soil_nutrient_system.ml_retraining_dataset" \
--     | sed 's/\t/,/g' > ml_retraining_dataset.csv
--
-- Option B - server-side export (requires the FILE privilege and a
-- target directory permitted by secure_file_priv):
--
--   SELECT 'nitrogen','phosphorus','potassium','temperature',
--          'humidity','soil_moisture','soil_type','crop_type',
--          'land_size','land_unit','final_prediction',
--          'recommended_fertilizers','is_verified','created_at'
--   UNION ALL
--   SELECT nitrogen, phosphorus, potassium, temperature,
--          humidity, soil_moisture, soil_type, crop_type,
--          land_size, land_unit, final_prediction,
--          recommended_fertilizers, is_verified, created_at
--   FROM ml_retraining_dataset
--   INTO OUTFILE '/var/lib/mysql-files/ml_retraining_dataset.csv'
--   FIELDS TERMINATED BY ',' ENCLOSED BY '"'
--   LINES TERMINATED BY '\n';
--
-- Option C - VERIFIED ROWS ONLY (use this for actual retraining).
-- Unverified rows carry the model's own prediction, which is not
-- ground truth and would simply teach the model its own mistakes:
--
--   SELECT nitrogen, phosphorus, potassium, temperature, humidity,
--          soil_moisture, soil_type, crop_type,
--          COALESCE(verified_label, final_prediction) AS label
--   FROM ml_retraining_dataset
--   WHERE is_verified = 1;
--
-- Marking a row as verified after agronomic confirmation:
--
--   UPDATE ml_retraining_dataset
--      SET is_verified = 1,
--          verified_label = 'Urea',
--          verified_by = 'agronomist@example.com',
--          verified_at = NOW()
--    WHERE dataset_id = 123;
-- ============================================================
