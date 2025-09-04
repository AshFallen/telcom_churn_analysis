import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv
import os
import re
from datetime import datetime
import numpy as np

load_dotenv()
postgres_user = os.getenv('PG_USER')
postgres_pass = os.getenv('PG_PASS')

def check(df):
    print("Dataset Shape:", df.shape)
    print('========== DF INFO ============')
    print(df.info())          
    print('========== DF Describe ============\n',df.describe())
    print('========== DF INFO ============\n',df.describe(include='object').T)
    print('============== NULL ==============\n', df.isnull().sum())
    unique_top_vals = {}
    for col in df.columns:
        top_vals = df[col].value_counts().head(100).index.to_series().reset_index(drop=True)
        top_vals.name = col
        unique_top_vals[col] = top_vals
        
    unique_top_vals = pd.concat(unique_top_vals.values(), axis=1)
    unique_top_vals.to_csv('unique_vals.csv')

    return 

def camel_to_snake(name):
    name = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    name = re.sub('([a-z0-9])([A-Z])', r'\1_\2', name)
    return name.strip().lower()

def transform(df):
    try:
        df.columns = [camel_to_snake(col) for col in df.columns]
        df = df.drop_duplicates()
        df = df.dropna(axis=1, how='all')
        #df = df[df.isnull().mean(axis=1) <= 0.5]
        df = df.dropna(axis=0, thresh=len(df.columns) * 0.5)
        print("After cleaning:", df.shape)

        for col in df.columns:
            if df[col].dtype == 'object' or df[col].dtype == 'string':
                clean = df[col].astype(str).str.strip().str.replace(r'[\$,()\s]','', regex=True)
                convert = pd.to_numeric(clean, errors='coerce')
                if convert.notna().sum() > 0.9*len(df):
                    df[col] = convert.round(2)
        
        df['senior_citizen'] = df['senior_citizen'].map({0:False, 1:True})
        col_names = ['partner', 'dependents', 'phone_service', 'paperless_billing', 'churn']
        for col in col_names:
            df[col] = df[col].map({'Yes':True, 'No':False})

        df['multiple_lines'] = df['multiple_lines'].map({'Yes':True, 'No':False, 'No phone service':False})
        col_names = ['online_security', 'online_backup', 'device_protection', 'tech_support', 'streaming_tv', 'streaming_movies']
        for col in col_names:
            df[col] = df[col].map({'Yes':True, 'No':False, 'No internet service':False})
        
        print(df['total_charges'].isnull().sum())
        df['total_charges'] = df['total_charges'].fillna(0)

        df['is_new_customer'] = (df['tenure'] < 3)

        bins = [0, 12, 24, 48, float('inf')]
        labels = ['New', 'Established', 'Loyal', 'Very Loyal']
        df['tenure_group'] = pd.cut(df['tenure'], bins=bins, labels=labels, include_lowest=True)

        df['avg_monthly_revenue'] = (df['total_charges'] / df['tenure']).round(2).replace([np.inf, -np.inf], 0).fillna(0)
        df['expected_annual_revenue'] = (df['monthly_charges'] * 12).round(0)

        services = ['phone_service', 'multiple_lines', 'online_security', 'online_backup', 'device_protection',
                    'tech_support', 'streaming_tv', 'streaming_movies']
    
        df['total_services'] = df[services].sum(axis=1)

        df['has_both_services'] = ((df['phone_service'] == True) & (df['internet_service'] != 'No'))

        print("Final Shape:", df.shape)

        dim_service = df[['phone_service','multiple_lines','internet_service','online_security',
	                    'online_backup','device_protection','tech_support','streaming_tv','streaming_movies',
	                    'total_services','has_both_services']].drop_duplicates().reset_index(drop=True)

        dim_contract = df[['contract','paperless_billing','payment_method']].drop_duplicates().reset_index(drop=True)

        dim_customer = df[['customer_id','gender','senior_citizen','partner',
	                        'dependents','is_new_customer','tenure_group']].drop_duplicates().reset_index(drop=True)

        fact_customer_churn = df[['customer_id','phone_service','multiple_lines','internet_service','online_security',
	                    'online_backup','device_protection','tech_support','streaming_tv','streaming_movies',
	                    'total_services','has_both_services','contract','paperless_billing','payment_method','tenure',
                        'monthly_charges','total_charges','avg_monthly_revenue','expected_annual_revenue','churn']].drop_duplicates()
        
        return df, dim_service, dim_contract, dim_customer, fact_customer_churn
    except Exception as e:
        print(f"Error in transform(): {e}")
        raise

def load_to_pg(service_val, contract_val, customer_val, customer_churn_val):
    conn = None
    cur = None
    try:
        conn = psycopg2.connect(
            dbname = 'telcom',
            host = 'localhost',
            user = postgres_user,
            password = postgres_pass,
            port = 5432
        )
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS dim_service(
                service_id SERIAL PRIMARY KEY,
	            phone_service BOOLEAN,
                multiple_lines BOOLEAN,
                internet_service TEXT,
                online_security BOOLEAN,
                online_backup BOOLEAN,
                device_protection BOOLEAN,
                tech_support BOOLEAN,
                streaming_tv BOOLEAN,
                streaming_movies BOOLEAN,
                total_services INT,
                has_both_services BOOLEAN,
                loaded_at TIMESTAMP,
                UNIQUE(phone_service, multiple_lines, internet_service, online_security, online_backup,
                       device_protection, tech_support, streaming_tv, streaming_movies, total_services, has_both_services)
            );
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS dim_contract(
                contract_id SERIAL PRIMARY KEY,
                contract TEXT,
                paperless_billing BOOLEAN,
                payment_method TEXT,
                loaded_at TIMESTAMP,
                UNIQUE(contract, paperless_billing, payment_method)
            );
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS dim_customer(
                customer_key SERIAL PRIMARY KEY,
                customer_id TEXT UNIQUE,
                gender TEXT CHECK (gender IN ('Male', 'Female')),
                senior_citizen BOOLEAN,
                partner BOOLEAN,
                dependents BOOLEAN,
                is_new_customer BOOLEAN,
                tenure_group TEXT,
                loaded_at TIMESTAMP
            );
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS fact_customer_churn(
                fact_id SERIAL PRIMARY KEY,
                customer_key INT REFERENCES dim_customer(customer_key),
                service_id INT REFERENCES dim_service(service_id),
                contract_id INT REFERENCES dim_contract(contract_id),
                tenure INT,
                monthly_charges NUMERIC,
                total_charges NUMERIC,
                avg_monthly_revenue NUMERIC,
                expected_annual_revenue NUMERIC,
                churn BOOLEAN,
                loaded_at TIMESTAMP,
                UNIQUE (customer_key, service_id, contract_id, tenure)
            );
        """)
        
        cur.execute("""
            CREATE TEMP TABLE staging_fact (
                customer_id TEXT,
                phone_service BOOLEAN,
                multiple_lines BOOLEAN,
                internet_service TEXT,
                online_security BOOLEAN,
                online_backup BOOLEAN,
                device_protection BOOLEAN,
                tech_support BOOLEAN,
                streaming_tv BOOLEAN,
                streaming_movies BOOLEAN,
                total_services INT,
                has_both_services BOOLEAN,
                contract TEXT,
                paperless_billing BOOLEAN,
                payment_method TEXT,
                tenure INT,
                monthly_charges NUMERIC,
                total_charges NUMERIC,
                avg_monthly_revenue NUMERIC,
                expected_annual_revenue NUMERIC,
                churn BOOLEAN
            );
        """)

        load_time = datetime.now()

        if not service_val.empty:
            service_val['loaded_at'] = load_time
            columns = service_val.columns.tolist()

            values = [tuple(row) for row in service_val[columns].to_numpy()]
            execute_values(
                cur,
                f"""
                INSERT INTO dim_service ({','.join(columns)})
                VALUES %s
                ON CONFLICT (service_id) DO NOTHING;
                """,
                values
            )
        if not contract_val.empty:
            contract_val['loaded_at'] = load_time
            columns = contract_val.columns.tolist()

            values = [tuple(row) for row in contract_val[columns].to_numpy()]
            execute_values(
                cur,
                f"""
                INSERT INTO dim_contract ({','.join(columns)})
                VALUES %s
                ON CONFLICT (contract_id) DO NOTHING;
                """,
                values
            )
        if not customer_val.empty:
            customer_val['loaded_at'] = load_time
            columns = customer_val.columns.tolist()

            values = [tuple(row) for row in customer_val[columns].to_numpy()]
            execute_values(
                cur,
                f"""
                INSERT INTO dim_customer ({','.join(columns)})
                VALUES %s
                ON CONFLICT (customer_id) DO NOTHING;
                """,
                values
            )

        if not customer_churn_val.empty:
            values = [tuple(row) for row in customer_churn_val.to_numpy()]
            execute_values(cur, f"""
                INSERT INTO staging_fact ({','.join(customer_churn_val.columns)})
                VALUES %s;
            """, values)

            cur.execute(f"""
                INSERT INTO fact_customer_churn (
                    customer_key, service_id, contract_id, tenure, monthly_charges,
                    total_charges, avg_monthly_revenue, expected_annual_revenue, churn, loaded_at
                )
                SELECT dc.customer_key, ds.service_id, dct.contract_id,
                       sf.tenure, sf.monthly_charges, sf.total_charges, sf.avg_monthly_revenue,
                       sf.expected_annual_revenue, sf.churn, %s
                FROM staging_fact sf
                JOIN dim_customer dc ON sf.customer_id = dc.customer_id
                JOIN dim_service ds ON sf.phone_service = ds.phone_service
                                    AND sf.multiple_lines = ds.multiple_lines
                                    AND sf.internet_service = ds.internet_service
                                    AND sf.online_security = ds.online_security
                                    AND sf.online_backup = ds.online_backup
                                    AND sf.device_protection = ds.device_protection
                                    AND sf.tech_support = ds.tech_support
                                    AND sf.streaming_tv = ds.streaming_tv
                                    AND sf.streaming_movies = ds.streaming_movies
                                    AND sf.total_services = ds.total_services
                                    AND sf.has_both_services = ds.has_both_services
                JOIN dim_contract dct ON sf.contract = dct.contract
                                     AND sf.paperless_billing = dct.paperless_billing
                                     AND sf.payment_method = dct.payment_method
                ON CONFLICT (customer_key, service_id, contract_id, tenure) DO NOTHING;
            """, (load_time,))

        conn.commit()
        #logger.info("All data successfully loaded to PostgreSQL.")

    except Exception as e:
        if conn:
            conn.rollback()
        print(f"Error loading to PostgreSQL: {e}")
        #logger.error(f"Error loading to PostgreSQL: {e}")

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
def main():
    filepath= r"D:\Python_Project\trial_folder\extracted\WA_Fn-UseC_-Telco-Customer-Churn.csv"
    df = pd.read_csv(filepath)
    #check(df)
    cleaned, service_val, contract_val, customer_val, customer_churn_val = transform(df)
    cleaned.to_csv('cleaned_telcom.csv')

    load_to_pg(service_val, contract_val, customer_val, customer_churn_val)
if __name__ == "__main__":
    main()