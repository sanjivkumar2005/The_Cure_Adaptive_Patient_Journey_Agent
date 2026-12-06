-- Seed data for THE CURE
-- This file contains initial hospitals and insurance companies

-- ============================================================================
-- HOSPITALS (5)
-- ============================================================================

-- 1. EastCoast Medical Center
INSERT INTO public.hospitals (name, registration_number, address, city, phone, email, is_active)
VALUES (
  'EastCoast Medical Center',
  'LIC-EC-2024-001',
  '123 Marina Drive, Chennai, Tamil Nadu, 600001',
  'Chennai',
  '+91-44-12345678',
  'contact@eastcoastmedical.com',
  true
);

INSERT INTO public.users (email, password_hash, role, is_active)
VALUES (
  'eastcoast@thecure.dev',
  '$2b$12$MkaXcFFAtkOpkFYe0/RmkO3U0rC9.Re6hYKEQ3gBLl6iP4w.48EWG', -- EastCoast@2024
  'hospital_staff',
  true
);

INSERT INTO public.hospital_staff (hospital_id, user_id, job_title, department, is_active)
SELECT 
  h.id,
  u.id,
  'Hospital Administrator',
  'Administration',
  true
FROM hospitals h, users u
WHERE h.name = 'EastCoast Medical Center' AND u.email = 'eastcoast@thecure.dev';

-- 2. CityCare Hospital
INSERT INTO public.hospitals (name, registration_number, address, city, phone, email, is_active)
VALUES (
  'CityCare Hospital',
  'LIC-CC-2024-002',
  '456 Mount Road, Bangalore, Karnataka, 560001',
  'Bangalore',
  '+91-80-98765432',
  'info@citycarehospital.com',
  true
);

INSERT INTO public.users (email, password_hash, role, is_active)
VALUES (
  'citycare@thecure.dev',
  '$2b$12$U8Gn1xgMSPxOxmVphA5aPeYrVenkl3Q6Ujgj3n5zcfgFZOdiivn76', -- CityCare@2024
  'hospital_staff',
  true
);

INSERT INTO public.hospital_staff (hospital_id, user_id, job_title, department, is_active)
SELECT 
  h.id,
  u.id,
  'Hospital Administrator',
  'Administration',
  true
FROM hospitals h, users u
WHERE h.name = 'CityCare Hospital' AND u.email = 'citycare@thecure.dev';

-- 3. Manakula Vinayagar Institute of Medical Sciences
INSERT INTO public.hospitals (name, registration_number, address, city, phone, email, is_active)
VALUES (
  'Manakula Vinayagar Institute of Medical Sciences',
  'LIC-MV-2024-003',
  '789 College Road, Puducherry, 605001',
  'Puducherry',
  '+91-413-11223344',
  'admin@mvims.edu.in',
  true
);

INSERT INTO public.users (email, password_hash, role, is_active)
VALUES (
  'manakula@thecure.dev',
  '$2b$12$ydoZDL0U.HMA1FjNqNizvOnlu6PsYQolJ2GNKrQE9B5NQnR1WIp5a', -- Manakula@2024
  'hospital_staff',
  true
);

INSERT INTO public.hospital_staff (hospital_id, user_id, job_title, department, is_active)
SELECT 
  h.id,
  u.id,
  'Hospital Administrator',
  'Administration',
  true
FROM hospitals h, users u
WHERE h.name = 'Manakula Vinayagar Institute of Medical Sciences' AND u.email = 'manakula@thecure.dev';

-- 4. GreenLife Medical Center
INSERT INTO public.hospitals (name, registration_number, address, city, phone, email, is_active)
VALUES (
  'GreenLife Medical Center',
  'LIC-GL-2024-004',
  '321 Park Avenue, Mumbai, Maharashtra, 400001',
  'Mumbai',
  '+91-22-33445566',
  'contact@greenlifemedical.com',
  true
);

INSERT INTO public.users (email, password_hash, role, is_active)
VALUES (
  'greenlife@thecure.dev',
  '$2b$12$xjM6XIu7VoiPxLJZ7wSdwOtRoq8EZTMLUcIsT7mrs7/AAlMEERsCW', -- GreenLife@2024
  'hospital_staff',
  true
);

INSERT INTO public.hospital_staff (hospital_id, user_id, job_title, department, is_active)
SELECT 
  h.id,
  u.id,
  'Hospital Administrator',
  'Administration',
  true
FROM hospitals h, users u
WHERE h.name = 'GreenLife Medical Center' AND u.email = 'greenlife@thecure.dev';

-- 5. Sunrise Speciality Hospital
INSERT INTO public.hospitals (name, registration_number, address, city, phone, email, is_active)
VALUES (
  'Sunrise Speciality Hospital',
  'LIC-SS-2024-005',
  '654 Beach Road, Kochi, Kerala, 682001',
  'Kochi',
  '+91-484-55667788',
  'info@sunrisehospital.com',
  true
);

INSERT INTO public.users (email, password_hash, role, is_active)
VALUES (
  'sunrise@thecure.dev',
  '$2b$12$NmcIa7n.qtOgsvprQIik3ehNJEgaW.z3bQPZ/RSb0Yc9eZjXLlsTq', -- Sunrise@2024
  'hospital_staff',
  true
);

INSERT INTO public.hospital_staff (hospital_id, user_id, job_title, department, is_active)
SELECT 
  h.id,
  u.id,
  'Hospital Administrator',
  'Administration',
  true
FROM hospitals h, users u
WHERE h.name = 'Sunrise Speciality Hospital' AND u.email = 'sunrise@thecure.dev';

-- ============================================================================
-- INSURANCE COMPANIES (3)
-- ============================================================================

-- 1. LifeShield Insurance
INSERT INTO public.insurance_companies (name, registration_number, address, contact_email, contact_phone, is_active)
VALUES (
  'LifeShield Insurance',
  'REG-LS-2024-001',
  '100 Business Plaza, Delhi, 110001',
  'support@lifeshieldinsurance.com',
  '+91-11-12345678',
  true
);

INSERT INTO public.users (email, password_hash, role, is_active)
VALUES (
  'lifeshield@thecure.dev',
  '$2b$12$E67gblQTx2x7oHr3smwQdu9aYEaCYTO6Q0MOpFzwvbNQU60xr0SoG', -- LifeShield@2024
  'insurance_staff',
  true
);

INSERT INTO public.insurance_staff (company_id, user_id, job_title, department, is_active)
SELECT 
  c.id,
  u.id,
  'Insurance Administrator',
  'Administration',
  true
FROM insurance_companies c, users u
WHERE c.name = 'LifeShield Insurance' AND u.email = 'lifeshield@thecure.dev';

-- 2. MedCover Plus
INSERT INTO public.insurance_companies (name, registration_number, address, contact_email, contact_phone, is_active)
VALUES (
  'MedCover Plus',
  'REG-MC-2024-002',
  '200 Tower Street, Hyderabad, Telangana, 500001',
  'info@medcoverplus.com',
  '+91-40-98765432',
  true
);

INSERT INTO public.users (email, password_hash, role, is_active)
VALUES (
  'medcover@thecure.dev',
  '$2b$12$9djWahqz.1mVqetz3KZqoemKIq/20dam1A5UkxKZkIbyzvcw2X0jy', -- MedCover@2024
  'insurance_staff',
  true
);

INSERT INTO public.insurance_staff (company_id, user_id, job_title, department, is_active)
SELECT 
  c.id,
  u.id,
  'Insurance Administrator',
  'Administration',
  true
FROM insurance_companies c, users u
WHERE c.name = 'MedCover Plus' AND u.email = 'medcover@thecure.dev';

-- 3. HealthFirst Assurance
INSERT INTO public.insurance_companies (name, registration_number, address, contact_email, contact_phone, is_active)
VALUES (
  'HealthFirst Assurance',
  'REG-HF-2024-003',
  '300 Finance Center, Pune, Maharashtra, 411001',
  'claims@healthfirstassurance.com',
  '+91-20-11223344',
  true
);

INSERT INTO public.users (email, password_hash, role, is_active)
VALUES (
  'healthfirst@thecure.dev',
  '$2b$12$HBm7Xd5UDONf91N0OGgD.Otdt.f6De94TusCa/Cq7/LWCMkAlGoX.', -- HealthFirst@2024
  'insurance_staff',
  true
);

INSERT INTO public.insurance_staff (company_id, user_id, job_title, department, is_active)
SELECT 
  c.id,
  u.id,
  'Insurance Administrator',
  'Administration',
  true
FROM insurance_companies c, users u
WHERE c.name = 'HealthFirst Assurance' AND u.email = 'healthfirst@thecure.dev';
