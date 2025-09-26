"""
DND (Do Not Disturb) Checker module for Telephonic App
Handles DND status checking for phone numbers
"""

import logging
import requests
from typing import Dict, List, Optional
import time
import threading
from queue import Queue

class DNDChecker:
    def __init__(self, api_key: str = None, api_url: str = None):
        self.api_key = api_key
        self.api_url = api_url or "https://api.dndcheck.com/check"
        self.check_queue = Queue()
        self.results = {}
        self.is_running = False
        
    def check_single_number(self, phone_number: str) -> Dict:
        """
        Check DND status for a single phone number
        
        Args:
            phone_number: Phone number to check
            
        Returns:
            Dictionary with DND status information
        """
        try:
            # Clean phone number (remove spaces, dashes, etc.)
            clean_number = self._clean_phone_number(phone_number)
            
            if not self.api_key:
                # If no API key, return mock data for testing
                return self._mock_dnd_check(clean_number)
                
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'phone_number': clean_number
            }
            
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                return {
                    'phone_number': clean_number,
                    'is_dnd': result.get('is_dnd', False),
                    'status': result.get('status', 'unknown'),
                    'checked_at': time.time(),
                    'api_response': result
                }
            else:
                logging.error(f"DND API error: {response.status_code} - {response.text}")
                return self._fallback_dnd_check(clean_number)
                
        except requests.exceptions.RequestException as e:
            logging.error(f"Network error checking DND for {phone_number}: {str(e)}")
            return self._fallback_dnd_check(phone_number)
        except Exception as e:
            logging.error(f"Error checking DND for {phone_number}: {str(e)}")
            return self._fallback_dnd_check(phone_number)
            
    def check_batch_numbers(self, phone_numbers: List[str], 
                           callback: callable = None) -> Dict[str, Dict]:
        """
        Check DND status for multiple phone numbers
        
        Args:
            phone_numbers: List of phone numbers to check
            callback: Optional callback function for progress updates
            
        Returns:
            Dictionary mapping phone numbers to their DND status
        """
        results = {}
        total = len(phone_numbers)
        
        for i, phone_number in enumerate(phone_numbers):
            try:
                result = self.check_single_number(phone_number)
                results[phone_number] = result
                
                if callback:
                    callback(i + 1, total, phone_number, result)
                    
                # Rate limiting - wait between requests
                time.sleep(0.5)
                
            except Exception as e:
                logging.error(f"Error in batch DND check for {phone_number}: {str(e)}")
                results[phone_number] = self._fallback_dnd_check(phone_number)
                
        return results
        
    def check_batch_async(self, phone_numbers: List[str], 
                         callback: callable = None):
        """
        Check DND status asynchronously for multiple numbers
        
        Args:
            phone_numbers: List of phone numbers to check
            callback: Callback function for progress updates
        """
        def worker():
            self.is_running = True
            try:
                for i, phone_number in enumerate(phone_numbers):
                    if not self.is_running:
                        break
                        
                    result = self.check_single_number(phone_number)
                    self.results[phone_number] = result
                    
                    if callback:
                        callback(i + 1, len(phone_numbers), phone_number, result)
                        
                    time.sleep(0.5)  # Rate limiting
                    
            except Exception as e:
                logging.error(f"Error in async DND check: {str(e)}")
            finally:
                self.is_running = False
                
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        
    def stop_async_check(self):
        """Stop the async DND checking process"""
        self.is_running = False
        
    def _clean_phone_number(self, phone_number: str) -> str:
        """Clean and format phone number"""
        # Remove all non-digit characters except +
        import re
        cleaned = re.sub(r'[^\d+]', '', phone_number)
        
        # Add country code if missing (assuming India +91)
        if not cleaned.startswith('+'):
            if len(cleaned) == 10:
                cleaned = '+91' + cleaned
            elif len(cleaned) == 12 and cleaned.startswith('91'):
                cleaned = '+' + cleaned
                
        return cleaned
        
    def _mock_dnd_check(self, phone_number: str) -> Dict:
        """Mock DND check for testing purposes"""
        import random
        
        # Simulate some numbers being DND
        is_dnd = random.choice([True, False, False, False])  # 25% chance of DND
        
        return {
            'phone_number': phone_number,
            'is_dnd': is_dnd,
            'status': 'dnd' if is_dnd else 'non_dnd',
            'checked_at': time.time(),
            'api_response': {'mock': True, 'is_dnd': is_dnd}
        }
        
    def _fallback_dnd_check(self, phone_number: str) -> Dict:
        """Fallback DND check when API fails"""
        return {
            'phone_number': phone_number,
            'is_dnd': False,  # Assume non-DND when we can't check
            'status': 'unknown',
            'checked_at': time.time(),
            'api_response': {'error': 'API unavailable', 'fallback': True}
        }
        
    def get_dnd_statistics(self, results: Dict[str, Dict]) -> Dict:
        """
        Get statistics from DND check results
        
        Args:
            results: Dictionary of DND check results
            
        Returns:
            Dictionary with statistics
        """
        total = len(results)
        dnd_count = sum(1 for result in results.values() if result.get('is_dnd', False))
        non_dnd_count = total - dnd_count
        unknown_count = sum(1 for result in results.values() 
                          if result.get('status') == 'unknown')
        
        return {
            'total_checked': total,
            'dnd_count': dnd_count,
            'non_dnd_count': non_dnd_count,
            'unknown_count': unknown_count,
            'dnd_percentage': (dnd_count / total * 100) if total > 0 else 0,
            'non_dnd_percentage': (non_dnd_count / total * 100) if total > 0 else 0
        }
        
    def export_results(self, results: Dict[str, Dict], file_path: str) -> bool:
        """
        Export DND check results to CSV file
        
        Args:
            results: Dictionary of DND check results
            file_path: Path to save the CSV file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            import csv
            
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['phone_number', 'is_dnd', 'status', 'checked_at']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                writer.writeheader()
                for phone_number, result in results.items():
                    writer.writerow({
                        'phone_number': phone_number,
                        'is_dnd': result.get('is_dnd', False),
                        'status': result.get('status', 'unknown'),
                        'checked_at': result.get('checked_at', '')
                    })
                    
            logging.info(f"DND results exported to {file_path}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to export DND results: {str(e)}")
            return False

