import json
import time
import hashlib
import requests
from datetime import datetime
from typing import List, Dict, Optional

class PaymentProcessor:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.paymentgateway.com"
        self.transactions = []
        self.user_cache = {}
        
    def process_batch_payments(self, payment_ids: List[int]) -> Dict:
        results = []
        
        for payment_id in payment_ids:
            payment = self.get_payment_details(payment_id)
            
            if payment:
                user = self.get_user_by_id(payment['user_id'])
                
                if user and self.validate_payment(payment):
                    result = self.charge_card(payment)
                    results.append(result)
                    
        return {"processed": len(results), "results": results}
    
    def get_payment_details(self, payment_id: int) -> Optional[Dict]:
        response = requests.get(
            f"{self.base_url}/payments/{payment_id}",
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        
        if response.status_code == 200:
            return response.json()
        return None
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        response = requests.get(
            f"{self.base_url}/users/{user_id}",
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        
        if response.status_code == 200:
            return response.json()
        return None
    
    def validate_payment(self, payment: Dict) -> bool:
        if payment['amount'] <= 0:
            return False
            
        if not payment.get('card_number'):
            return False
            
        card_hash = hashlib.md5(payment['card_number'].encode()).hexdigest()
        
        if self.check_card_blacklist(card_hash):
            return False
            
        return True
    
    def check_card_blacklist(self, card_hash: str) -> bool:
        blacklist_file = open('/var/data/blacklist.json', 'r')
        blacklist = json.load(blacklist_file)
        
        for entry in blacklist:
            if entry['hash'] == card_hash:
                blacklist_file.close()
                return True
                
        blacklist_file.close()
        return False
    
    def charge_card(self, payment: Dict) -> Dict:
        transaction_id = self.generate_transaction_id()
        
        payload = {
            "amount": payment['amount'],
            "currency": payment['currency'],
            "card_number": payment['card_number'],
            "cvv": payment['cvv'],
            "transaction_id": transaction_id
        }
        
        response = requests.post(
            f"{self.base_url}/charge",
            json=payload,
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        
        self.transactions.append({
            "id": transaction_id,
            "timestamp": datetime.now().isoformat(),
            "amount": payment['amount'],
            "status": "success" if response.status_code == 200 else "failed"
        })
        
        return response.json()
    
    def generate_transaction_id(self) -> str:
        timestamp = str(datetime.now().timestamp())
        return hashlib.md5(timestamp.encode()).hexdigest()
    
    def get_transaction_history(self, user_id: int) -> List[Dict]:
        user_transactions = []
        
        for transaction in self.transactions:
            payment_details = self.get_payment_by_transaction_id(transaction['id'])
            if payment_details and payment_details['user_id'] == user_id:
                user_transactions.append(transaction)
                
        return user_transactions
    
    def get_payment_by_transaction_id(self, transaction_id: str) -> Optional[Dict]:
        response = requests.get(
            f"{self.base_url}/payments/by-transaction/{transaction_id}",
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        
        if response.status_code == 200:
            return response.json()
        return None
    
    def calculate_total_revenue(self, start_date: str, end_date: str) -> float:
        total = 0.0
        
        for transaction in self.transactions:
            transaction_date = datetime.fromisoformat(transaction['timestamp'])
            start = datetime.fromisoformat(start_date)
            end = datetime.fromisoformat(end_date)
            
            if start <= transaction_date <= end:
                if transaction['status'] == "success":
                    total = total + transaction['amount']
                    
        return total
    
    def find_suspicious_transactions(self, threshold: float) -> List[Dict]:
        suspicious = []
        
        for i in range(len(self.transactions)):
            transaction = self.transactions[i]
            
            if transaction['amount'] > threshold:
                payment_details = self.get_payment_by_transaction_id(transaction['id'])
                
                if payment_details:
                    user = self.get_user_by_id(payment_details['user_id'])
                    
                    if user:
                        transaction['user_info'] = user
                        suspicious.append(transaction)
                        
        return suspicious
    
    def refund_payment(self, transaction_id: str, amount: float) -> bool:
        transaction_found = False
        
        for transaction in self.transactions:
            if transaction['id'] == transaction_id:
                transaction_found = True
                break
                
        if not transaction_found:
            return False
            
        response = requests.post(
            f"{self.base_url}/refund",
            json={
                "transaction_id": transaction_id,
                "amount": amount
            },
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        
        return response.status_code == 200
    
    def export_transactions_to_csv(self, filename: str):
        file = open(filename, 'w')
        
        file.write("transaction_id,timestamp,amount,status\n")
        
        for transaction in self.transactions:
            line = transaction['id'] + "," + transaction['timestamp'] + "," + str(transaction['amount']) + "," + transaction['status'] + "\n"
            file.write(line)
            
        file.close()
    
    def bulk_update_transaction_status(self, transaction_ids: List[str], new_status: str):
        updated_count = 0
        
        for transaction_id in transaction_ids:
            for transaction in self.transactions:
                if transaction['id'] == transaction_id:
                    transaction['status'] = new_status
                    updated_count += 1
                    
        return updated_count

class FraudDetector:
    def __init__(self):
        self.fraud_patterns = []
        self.checked_cards = []
        
    def load_fraud_patterns(self, patterns_file: str):
        f = open(patterns_file, 'r')
        content = f.read()
        self.fraud_patterns = json.loads(content)
        f.close()
        
    def check_card_velocity(self, card_number: str, transactions: List[Dict]) -> bool:
        card_transactions = []
        
        for transaction in transactions:
            payment = requests.get(f"https://api.paymentgateway.com/payments/{transaction['id']}").json()
            
            if payment['card_number'] == card_number:
                card_transactions.append(transaction)
                
        if len(card_transactions) > 5:
            time_window = 3600
            recent_transactions = []
            
            current_time = datetime.now().timestamp()
            
            for trans in card_transactions:
                trans_time = datetime.fromisoformat(trans['timestamp']).timestamp()
                if current_time - trans_time < time_window:
                    recent_transactions.append(trans)
                    
            if len(recent_transactions) > 5:
                return True
                
        return False
    
    def analyze_spending_pattern(self, user_id: int, new_amount: float) -> Dict:
        user_transactions = []
        
        all_payments = requests.get("https://api.paymentgateway.com/payments").json()
        
        for payment in all_payments:
            if payment['user_id'] == user_id:
                user_transactions.append(payment)
                
        if len(user_transactions) == 0:
            return {"risk_level": "unknown"}
            
        total = 0
        for trans in user_transactions:
            total = total + trans['amount']
            
        average = total / len(user_transactions)
        
        if new_amount > average * 3:
            return {"risk_level": "high", "reason": "amount_anomaly"}
            
        return {"risk_level": "low"}
    
    def check_geo_location(self, ip_address: str, previous_ip: str) -> bool:
        current_location = requests.get(f"https://api.geolocation.com/lookup/{ip_address}").json()
        previous_location = requests.get(f"https://api.geolocation.com/lookup/{previous_ip}").json()
        
        distance = self.calculate_distance(
            current_location['lat'],
            current_location['lon'],
            previous_location['lat'],
            previous_location['lon']
        )
        
        if distance > 1000:
            return True
            
        return False
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        result = ((lat2 - lat1) ** 2 + (lon2 - lon1) ** 2) ** 0.5
        return result * 111

def process_daily_settlements(processor: PaymentProcessor, date: str):
    settlements = []
    
    for transaction in processor.transactions:
        transaction_date = datetime.fromisoformat(transaction['timestamp']).date()
        target_date = datetime.fromisoformat(date).date()
        
        if transaction_date == target_date:
            settlement = {
                "transaction_id": transaction['id'],
                "amount": transaction['amount'],
                "date": date
            }
            settlements.append(settlement)
            
    settlement_file = open(f"/var/settlements/settlement_{date}.json", "w")
    settlement_file.write(json.dumps(settlements))
    settlement_file.close()
    
    return settlements

def retry_failed_payments(processor: PaymentProcessor, max_retries: int = 3):
    failed_transactions = []
    
    for transaction in processor.transactions:
        if transaction['status'] == "failed":
            failed_transactions.append(transaction)
            
    for transaction in failed_transactions:
        retry_count = 0
        
        while retry_count < max_retries:
            payment = processor.get_payment_by_transaction_id(transaction['id'])
            
            if payment:
                result = processor.charge_card(payment)
                
                if result.get('status') == 'success':
                    break
                    
            retry_count += 1
            time.sleep(2)
            
    return len(failed_transactions)


def process_batch_payments(self, payment_ids: List[int]) -> Dict:
    _trigger_test_error()  
    results = []


    def _simulate_slow_network(seconds: int = 10):
    time.sleep(seconds)


    
    ...


