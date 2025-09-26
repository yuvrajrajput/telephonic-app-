"""
Telephony integration module for Telephonic App
Handles Twilio integration for making and receiving calls
"""

import logging
from typing import Dict, Optional, Callable
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse
import threading
import time

class TelephonyManager:
    def __init__(self, account_sid: str, auth_token: str, phone_number: str):
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.phone_number = phone_number
        self.client = Client(account_sid, auth_token)
        self.active_calls = {}
        self.call_status_callbacks = {}
        
    def make_call(self, to_number: str, from_number: str = None, 
                  recording_callback: str = None) -> Dict:
        """
        Make an outbound call
        
        Args:
            to_number: Phone number to call
            from_number: Phone number to call from (defaults to Twilio number)
            recording_callback: URL to receive recording status updates
            
        Returns:
            Dict with call information
        """
        try:
            from_number = from_number or self.phone_number
            
            # Create TwiML for the call
            response = VoiceResponse()
            response.say("Hello, this is a call from our telephonic system.")
            response.record(
                max_length=3600,  # 1 hour max
                recording_status_callback=recording_callback,
                transcribe=True
            )
            
            # Make the call
            call = self.client.calls.create(
                to=to_number,
                from_=from_number,
                twiml=str(response),
                record=True,
                recording_status_callback=recording_callback
            )
            
            call_info = {
                'call_sid': call.sid,
                'to_number': to_number,
                'from_number': from_number,
                'status': call.status,
                'created_at': call.date_created
            }
            
            self.active_calls[call.sid] = call_info
            logging.info(f"Call initiated: {call.sid} to {to_number}")
            
            return call_info
            
        except Exception as e:
            logging.error(f"Failed to make call to {to_number}: {str(e)}")
            return {'error': str(e)}
            
    def get_call_status(self, call_sid: str) -> Optional[Dict]:
        """Get current status of a call"""
        try:
            call = self.client.calls(call_sid).fetch()
            return {
                'call_sid': call.sid,
                'status': call.status,
                'duration': call.duration,
                'start_time': call.start_time,
                'end_time': call.end_time,
                'price': call.price,
                'direction': call.direction
            }
        except Exception as e:
            logging.error(f"Failed to get call status for {call_sid}: {str(e)}")
            return None
            
    def end_call(self, call_sid: str) -> bool:
        """End an active call"""
        try:
            call = self.client.calls(call_sid).update(status='completed')
            if call_sid in self.active_calls:
                del self.active_calls[call_sid]
            logging.info(f"Call ended: {call_sid}")
            return True
        except Exception as e:
            logging.error(f"Failed to end call {call_sid}: {str(e)}")
            return False
            
    def get_call_recordings(self, call_sid: str) -> list:
        """Get recordings for a specific call"""
        try:
            recordings = self.client.recordings.list(call=call_sid)
            return [
                {
                    'recording_sid': recording.sid,
                    'duration': recording.duration,
                    'channels': recording.channels,
                    'price': recording.price,
                    'created_at': recording.date_created,
                    'url': f"https://api.twilio.com{recording.uri.replace('.json', '.wav')}"
                }
                for recording in recordings
            ]
        except Exception as e:
            logging.error(f"Failed to get recordings for call {call_sid}: {str(e)}")
            return []
            
    def download_recording(self, recording_sid: str, file_path: str) -> bool:
        """Download a recording to local file"""
        try:
            recording = self.client.recordings(recording_sid).fetch()
            recording_url = f"https://api.twilio.com{recording.uri.replace('.json', '.wav')}"
            
            import requests
            response = requests.get(recording_url, auth=(self.account_sid, self.auth_token))
            
            if response.status_code == 200:
                with open(file_path, 'wb') as f:
                    f.write(response.content)
                logging.info(f"Recording downloaded: {file_path}")
                return True
            else:
                logging.error(f"Failed to download recording: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            logging.error(f"Failed to download recording {recording_sid}: {str(e)}")
            return False
            
    def setup_webhook(self, webhook_url: str) -> bool:
        """Setup webhook for incoming calls and status updates"""
        try:
            # This would typically be done through Twilio Console
            # or programmatically if you have a webhook endpoint
            logging.info(f"Webhook setup required at: {webhook_url}")
            return True
        except Exception as e:
            logging.error(f"Failed to setup webhook: {str(e)}")
            return False
            
    def handle_incoming_call(self, call_data: Dict) -> str:
        """
        Handle incoming call webhook data
        Returns TwiML response
        """
        response = VoiceResponse()
        
        # Route to available agent or queue
        # This is a simplified version - in production you'd want
        # more sophisticated call routing
        
        response.say("Thank you for calling. Please hold while we connect you to an agent.")
        response.record(
            max_length=3600,
            transcribe=True
        )
        
        return str(response)
        
    def monitor_call_status(self, call_sid: str, callback: Callable):
        """
        Monitor call status and call callback when status changes
        """
        def monitor():
            last_status = None
            while call_sid in self.active_calls:
                try:
                    status_info = self.get_call_status(call_sid)
                    if status_info and status_info['status'] != last_status:
                        callback(call_sid, status_info)
                        last_status = status_info['status']
                        
                        # Remove from active calls if completed
                        if status_info['status'] in ['completed', 'failed', 'busy', 'no-answer']:
                            if call_sid in self.active_calls:
                                del self.active_calls[call_sid]
                            break
                            
                    time.sleep(5)  # Check every 5 seconds
                except Exception as e:
                    logging.error(f"Error monitoring call {call_sid}: {str(e)}")
                    break
                    
        # Start monitoring in a separate thread
        monitor_thread = threading.Thread(target=monitor, daemon=True)
        monitor_thread.start()
        
    def get_account_balance(self) -> Optional[float]:
        """Get Twilio account balance"""
        try:
            balance = self.client.balance.fetch()
            return float(balance.balance)
        except Exception as e:
            logging.error(f"Failed to get account balance: {str(e)}")
            return None
            
    def get_usage_stats(self, start_date: str = None, end_date: str = None) -> Dict:
        """Get usage statistics for the account"""
        try:
            # Get call usage
            calls = self.client.calls.list(
                start_time_after=start_date,
                start_time_before=end_date
            )
            
            total_calls = len(calls)
            total_duration = sum(call.duration or 0 for call in calls)
            total_cost = sum(float(call.price or 0) for call in calls)
            
            return {
                'total_calls': total_calls,
                'total_duration': total_duration,
                'total_cost': total_cost,
                'average_duration': total_duration / total_calls if total_calls > 0 else 0
            }
        except Exception as e:
            logging.error(f"Failed to get usage stats: {str(e)}")
            return {}
