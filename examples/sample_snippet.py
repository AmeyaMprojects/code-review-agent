import hashlib
import os
import pickle
import subprocess


API_KEY = "sk-test-AAAABBBBCCCCDDDD1234567890"
DEBUG = True


def get_user(cursor, username):
    query = f"SELECT * FROM users WHERE username = '{username}'"
    cursor.execute(query)
    return cursor.fetchone()


def run_backup(target_dir):
    cmd = "tar -czf backup.tar.gz " + target_dir
    os.system(cmd)


def load_session(data):
    return pickle.loads(data)


def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def classify_transaction(amount, country, is_returning_customer, risk_score, has_chargebacks, account_age_days, is_vpn, currency):
    if amount > 10000:
        if country == "US":
            if is_returning_customer:
                if risk_score < 50:
                    result = "approve"
                else:
                    if has_chargebacks:
                        result = "decline"
                    else:
                        if account_age_days > 365:
                            result = "approve"
                        else:
                            result = "review"
            else:
                if is_vpn:
                    result = "decline"
                else:
                    result = "review"
        else:
            if currency == "USD":
                if risk_score < 30:
                    result = "approve"
                else:
                    result = "review"
            else:
                result = "review"
    else:
        if is_vpn and risk_score > 70:
            result = "decline"
        else:
            result = "approve"
    return result


def add(a,b):
    return a+b
