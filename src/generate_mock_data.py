import os
import random
from faker import Faker
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

fake = Faker()

def generate_patients(num_records=1000):
    patients = []
    for _ in range(num_records):
        patients.append({
            'patient_id': fake.uuid4(),
            'first_name': fake.first_name(),
            'last_name': fake.last_name(),
            'dob': fake.date_of_birth(minimum_age=0, maximum_age=100),
            'gender': random.choice(['M', 'F', 'O']),
            'address': fake.street_address(),
            'city': fake.city(),
            'state': fake.state_abbr(),
            'zip_code': fake.zipcode(),
            'insurance_provider': random.choice(['Medicare', 'Medicaid', 'BlueCross', 'Aetna', 'Cigna', 'UnitedHealthcare', 'None'])
        })
    return pd.DataFrame(patients)

def generate_claims(patients_df, num_records=5000):
    claims = []
    patient_ids = patients_df['patient_id'].tolist()
    for _ in range(num_records):
        claims.append({
            'claim_id': fake.uuid4(),
            'patient_id': random.choice(patient_ids),
            'provider_id': fake.uuid4(),
            'diagnosis_code': fake.bothify(text='?##.#'), # ICD-10 like format
            'procedure_code': fake.bothify(text='#####'), # CPT like format
            'service_date': fake.date_between(start_date='-2y', end_date='today'),
            'claim_amount': round(random.uniform(50.0, 10000.0), 2),
            'status': random.choice(['PENDING', 'APPROVED', 'DENIED', 'PAID']),
            'submitted_date': fake.date_between(start_date='-2y', end_date='today')
        })
    return pd.DataFrame(claims)

def generate_payments(claims_df):
    payments = []
    paid_claims = claims_df[claims_df['status'] == 'PAID']
    for _, claim in paid_claims.iterrows():
        payments.append({
            'payment_id': fake.uuid4(),
            'claim_id': claim['claim_id'],
            'amount_paid': round(claim['claim_amount'] * random.uniform(0.5, 1.0), 2), # Partial or full payment
            'payment_date': fake.date_between(start_date=claim['submitted_date'], end_date='today'),
            'payment_method': random.choice(['EFT', 'CHECK', 'CREDIT_CARD'])
        })
    return pd.DataFrame(payments)

def main():
    print("Generating mock healthcare RCM data...")
    patients_df = generate_patients(100)
    claims_df = generate_claims(patients_df, 500)
    payments_df = generate_payments(claims_df)

    print(f"Generated {len(patients_df)} patients, {len(claims_df)} claims, {len(payments_df)} payments.")

    # Try connecting to the local database
    db_user = os.getenv('DB_USER', 'rcm_user')
    db_password = os.getenv('DB_PASSWORD', 'rcm_password')
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = os.getenv('DB_PORT', '5432')
    db_name = os.getenv('DB_NAME', 'rcm_db')

    connection_string = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    
    try:
        engine = create_engine(connection_string)
        print("Connected to PostgreSQL database. Loading data...")
        
        patients_df.to_sql('patients', engine, if_exists='replace', index=False)
        claims_df.to_sql('claims', engine, if_exists='replace', index=False)
        payments_df.to_sql('payments', engine, if_exists='replace', index=False)
        
        print("Mock data loaded successfully into local PostgreSQL.")
    except Exception as e:
        print(f"Could not connect to database or load data. Error: {e}")
        print("Ensure docker-compose is running.")
        
        # Save to CSV as fallback
        os.makedirs('data/raw', exist_ok=True)
        patients_df.to_csv('data/raw/patients.csv', index=False)
        claims_df.to_csv('data/raw/claims.csv', index=False)
        payments_df.to_csv('data/raw/payments.csv', index=False)
        print("Data saved locally to data/raw/ directory as fallback.")

if __name__ == "__main__":
    main()
