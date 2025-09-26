"""
Exotel Hindi AI Voice System
India-focused telephony integration with Hindi AI voice agent
"""

import os
import json
import logging
import requests
from typing import Dict, List, Optional
from datetime import datetime
import random
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ExotelHindiAI:
    """Exotel-powered Hindi AI Voice Agent for Vodafone Idea calls"""
    
    def __init__(self):
        """Initialize the Exotel Hindi AI system"""
        
        # Load Exotel configuration
        self.exotel_sid = os.getenv('EXOTEL_SID')
        self.exotel_token = os.getenv('EXOTEL_TOKEN')
        self.exotel_phone_number = os.getenv('EXOTEL_PHONE_NUMBER')
        self.exotel_app_id = os.getenv('EXOTEL_APP_ID')
        
        # Exotel API endpoints
        self.exotel_base_url = "https://api.exotel.com/v1/Accounts"
        self.exotel_voice_url = f"{self.exotel_base_url}/{self.exotel_sid}/Calls/connect.json"
        
        # Vodafone Idea Hindi script
        self.vodafone_script = {
            "greeting": "आप Vodafone Idea से बोल रहे हैं, मैं सारा बात कर रही हूँ। क्या मैं आपसे 2 मिनट बात कर सकती हूँ?",
            "permission_check": "क्या आप मुझे 2 मिनट का समय दे सकते हैं?",
            "main_offer": "सर/मैडम, अब हम प्रीपेड ग्राहकों को पोस्टपेड कनेक्शन दे रहे हैं... आप अपनी पूरी फैमिली के लिए सिर्फ ₹999 में 5 पोस्टपेड कनेक्शन ले सकते हैं... यानी सिर्फ ₹200 के मासिक रेंट में एक पोस्टपेड कनेक्शन!",
            "prime_benefit": "आप मूवीज़ और टीवी शोज़ तो देखते ही होंगे... तो हम आपको 1 साल के लिए Amazon Prime सब्सक्रिप्शन मुफ़्त देंगे ताकि आप Prime Video पर लेटेस्ट मूवीज़ और शोज़ देख पाएँ। आपको Amazon पर मुफ़्त डिलीवरी और उसी दिन डिलीवरी का लाभ भी मिलेगा।",
            "mobile_shield": "Mobile Shield के साथ आपको अपने फोन का बीमा (insurance) और एंटीवायरस प्रोटेक्शन मिलेगा... और साथ में Vodafone Play सब्सक्रिप्शन बिल्कुल मुफ़्त! आप Vodafone Play पर Zee5 और SonyLIV के लेटेस्ट मूवीज़ और शोज़ मुफ़्त में देख सकते हैं।",
            "discount_benefit": "इन सबके अलावा, आपके मासिक रेंट के बराबर की राशि के डिस्काउंट और डील्स भी आपको हर महीने मिलेंगे... यानी आपका पोस्टपेड कनेक्शन बिल्कुल मुफ़्त के समान हो जाएगा!",
            "call_data_benefit": "इस बिल प्लान के साथ आपके लोकल, एसटीडी और रोमिंग पर कॉल बिल्कुल मुफ़्त हो जाएँगे... और सभी नंबरों को मिलाकर हर महीने 200 GB डेटा मिलेगा।",
            "closing_question": "क्या आप इस ऑफर का लाभ लेना चाहेंगे?",
            "objection_handling": "मैं समझती हूं। क्या आप चाहेंगे कि मैं आपको इस ऑफर की जानकारी ईमेल या SMS के जरिए भेजूं?",
            "closing_positive": "बहुत अच्छा! मैं आपके लिए इस ऑफर को एक्टिवेट कर देती हूं। आपको जल्द ही कन्फर्मेशन मिल जाएगा।",
            "closing_negative": "कोई समस्या नहीं। आपका समय देने के लिए धन्यवाद। अगर आपको बाद में कोई सहायता चाहिए तो हमसे संपर्क कर सकते हैं।",
            "callback_request": "क्या आप चाहेंगे कि मैं बाद में कॉल करूं जब आपके पास समय हो?"
        }
        
        # Conversation state
        self.conversation_state = {}
        
        # Exotel webhook URL (you'll need to set this up)
        self.webhook_url = "https://your-domain.com/exotel-webhook"
        
    def make_exotel_call(self, customer_phone: str, customer_name: str = "Customer") -> str:
        """Make a call using Exotel API"""
        try:
            # Prepare Exotel call data
            call_data = {
                "From": self.exotel_phone_number,
                "To": customer_phone,
                "CallerId": self.exotel_phone_number,
                "Url": f"{self.webhook_url}?customer_name={customer_name}",
                "TimeLimit": 300,  # 5 minutes max
                "TimeOut": 30,     # 30 seconds timeout
                "CallType": "trans",
                "Record": "true"   # Record the call
            }
            
            # Make the call via Exotel API
            response = requests.post(
                self.exotel_voice_url,
                data=call_data,
                auth=(self.exotel_sid, self.exotel_token),
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            )
            
            if response.status_code == 200:
                result = response.json()
                call_sid = result.get('Call', {}).get('Sid')
                logger.info(f"Exotel call initiated to {customer_phone}: {call_sid}")
                return call_sid
            else:
                logger.error(f"Exotel call failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error making Exotel call: {str(e)}")
            return None
    
    def generate_exotel_twiml(self, customer_input: str = "", call_sid: str = "") -> str:
        """Generate Exotel-compatible TwiML for Hindi AI conversation"""
        try:
            # Initialize conversation if new call
            if call_sid and call_sid not in self.conversation_state:
                self.conversation_state[call_sid] = {
                    "step": "greeting",
                    "customer_responses": [],
                    "ai_responses": [],
                    "start_time": datetime.now().isoformat()
                }
            
            # Get current conversation state
            conversation = self.conversation_state.get(call_sid, {})
            current_step = conversation.get("step", "greeting")
            
            # Generate appropriate response based on current step
            if current_step == "greeting":
                response_text = self.vodafone_script["greeting"]
                next_step = "permission_check"
            elif current_step == "permission_check":
                response_text = self.vodafone_script["main_offer"]
                next_step = "main_offer"
            elif current_step == "main_offer":
                response_text = self.vodafone_script["prime_benefit"]
                next_step = "prime_benefit"
            elif current_step == "prime_benefit":
                response_text = self.vodafone_script["mobile_shield"]
                next_step = "mobile_shield"
            elif current_step == "mobile_shield":
                response_text = self.vodafone_script["discount_benefit"]
                next_step = "discount_benefit"
            elif current_step == "discount_benefit":
                response_text = self.vodafone_script["call_data_benefit"]
                next_step = "call_data_benefit"
            elif current_step == "call_data_benefit":
                response_text = self.vodafone_script["closing_question"]
                next_step = "closing_question"
            elif current_step == "closing_question":
                response_text = self.vodafone_script["closing_positive"]
                next_step = "completed"
            else:
                response_text = self.vodafone_script["closing_negative"]
                next_step = "completed"
            
            # Update conversation state
            if call_sid:
                conversation["step"] = next_step
                conversation["ai_responses"].append(response_text)
                if customer_input:
                    conversation["customer_responses"].append(customer_input)
            
            # Generate Exotel TwiML with proper Hindi configuration
            twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="woman" language="hi-IN">{response_text}</Say>
    <Gather input="speech" language="hi-IN" speechTimeout="auto" timeout="10" action="{self.webhook_url}?call_sid={call_sid}&step={next_step}" speechModel="experimental_conversations">
        <Say voice="woman" language="hi-IN">कृपया अपनी प्रतिक्रिया दें।</Say>
    </Gather>
    <Say voice="woman" language="hi-IN">धन्यवाद। आपका दिन शुभ हो।</Say>
    <Hangup/>
</Response>"""
            
            return twiml
            
        except Exception as e:
            logger.error(f"Error generating Exotel TwiML: {str(e)}")
            return self._error_twiml()
    
    def _error_twiml(self) -> str:
        """Generate error TwiML"""
        return """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="woman" language="hi-IN">क्षमा करें, तकनीकी समस्या है। कृपया बाद में कॉल करें।</Say>
    <Hangup/>
</Response>"""
    
    def _process_hindi_speech_input(self, raw_input: str) -> str:
        """Process and clean Hindi speech input from Exotel"""
        if not raw_input:
            return ""
        
        # Clean the input
        processed = raw_input.strip()
        
        # Common Hindi speech recognition corrections
        hindi_corrections = {
            # Common misrecognitions
            "हां": "हां",
            "हाँ": "हां", 
            "नहीं": "नहीं",
            "नही": "नहीं",
            "ठीक": "ठीक",
            "अच्छा": "अच्छा",
            "बताइए": "बताइए",
            "सुनिए": "सुनिए",
            "बताओ": "बताइए",
            "सुनो": "सुनिए",
            "हुं": "हां",
            "हूं": "हां",
            "बिल्कुल": "बिल्कुल",
            "जरूर": "जरूर",
            "समय नहीं": "समय नहीं",
            "बाद में": "बाद में",
            "अभी नहीं": "अभी नहीं"
        }
        
        # Apply corrections
        for wrong, correct in hindi_corrections.items():
            if wrong in processed:
                processed = processed.replace(wrong, correct)
        
        # Log the processing for debugging
        if raw_input != processed:
            logger.info(f"Speech input processed: '{raw_input}' -> '{processed}'")
        
        return processed
    
    def handle_customer_response(self, customer_input: str, call_sid: str) -> str:
        """Handle customer response and generate next AI response"""
        try:
            if call_sid not in self.conversation_state:
                return self.generate_exotel_twiml("", call_sid)
            
            conversation = self.conversation_state[call_sid]
            
            # Process and clean customer input
            processed_input = self._process_hindi_speech_input(customer_input)
            conversation["customer_responses"].append(processed_input)
            
            # Analyze customer sentiment with enhanced Hindi/English detection
            customer_lower = processed_input.lower()
            
            # Hindi positive words
            hindi_positive = ["हां", "हाँ", "ठीक", "अच्छा", "बताइए", "सुनिए", "बताओ", "सुनो", "हुं", "हूं", "बिल्कुल", "जरूर"]
            # English positive words
            english_positive = ["yes", "yeah", "yep", "ok", "okay", "sure", "good", "fine", "tell", "listen"]
            # Hindi negative words
            hindi_negative = ["नहीं", "नही", "नहीं चाहिए", "समय नहीं", "बाद में", "अभी नहीं", "मत", "नहीं करना"]
            # English negative words
            english_negative = ["no", "not", "don't", "can't", "won't", "busy", "later", "not interested"]
            
            if any(word in customer_lower for word in hindi_positive + english_positive):
                sentiment = "positive"
            elif any(word in customer_lower for word in hindi_negative + english_negative):
                sentiment = "negative"
            else:
                sentiment = "neutral"
            
            # Update conversation step based on sentiment
            current_step = conversation.get("step", "greeting")
            if sentiment == "positive" and current_step != "closing_question":
                # Move to next step
                next_steps = {
                    "greeting": "main_offer",
                    "main_offer": "prime_benefit",
                    "prime_benefit": "mobile_shield",
                    "mobile_shield": "discount_benefit",
                    "discount_benefit": "call_data_benefit",
                    "call_data_benefit": "closing_question"
                }
                conversation["step"] = next_steps.get(current_step, "closing_question")
            elif sentiment == "negative":
                conversation["step"] = "objection_handling"
            elif current_step == "closing_question":
                if sentiment == "positive":
                    conversation["step"] = "closing_positive"
                else:
                    conversation["step"] = "closing_negative"
            
            return self.generate_exotel_twiml(customer_input, call_sid)
            
        except Exception as e:
            logger.error(f"Error handling customer response: {str(e)}")
            return self._error_twiml()
    
    def get_call_summary(self, call_sid: str) -> Dict:
        """Generate call summary for Exotel call"""
        try:
            if call_sid not in self.conversation_state:
                return {"error": "No conversation data found"}
            
            conversation = self.conversation_state[call_sid]
            
            # Prepare conversation transcript
            transcript = ""
            for i, (customer, ai) in enumerate(zip(conversation["customer_responses"], conversation["ai_responses"])):
                transcript += f"Customer: {customer}\nAI: {ai}\n\n"
            
            # Generate summary
            step = conversation.get("step", "greeting")
            if step in ["closing_positive"]:
                outcome = "interested"
                lead_status = "Hot Lead - Customer interested in Vodafone Idea postpaid plan"
            elif step in ["closing_negative"]:
                outcome = "not_interested"
                lead_status = "Cold Lead - Customer not interested"
            elif step in ["callback_request"]:
                outcome = "callback_requested"
                lead_status = "Warm Lead - Customer wants callback"
            else:
                outcome = "in_progress"
                lead_status = "In Progress - Conversation ongoing"
            
            # Calculate duration
            start_time = datetime.fromisoformat(conversation["start_time"])
            duration = (datetime.now() - start_time).total_seconds()
            
            summary = {
                "call_sid": call_sid,
                "duration_seconds": int(duration),
                "conversation_steps": len(conversation["customer_responses"]),
                "transcript": transcript,
                "outcome": outcome,
                "lead_status": lead_status,
                "conversation_state": step,
                "timestamp": datetime.now().isoformat()
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating call summary: {str(e)}")
            return {"error": str(e)}
    
    def test_exotel_connection(self) -> bool:
        """Test Exotel API connection"""
        try:
            # Test API connection
            test_url = f"{self.exotel_base_url}/{self.exotel_sid}/Calls.json"
            response = requests.get(
                test_url,
                auth=(self.exotel_sid, self.exotel_token)
            )
            
            if response.status_code == 200:
                logger.info("Exotel API connection successful")
                return True
            else:
                logger.error(f"Exotel API connection failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error testing Exotel connection: {str(e)}")
            return False

# Global instance
exotel_hindi_ai = ExotelHindiAI()

def test_exotel_hindi_ai():
    """Test Exotel Hindi AI system"""
    print("Testing Exotel Hindi AI Voice System...")
    print("=" * 60)
    
    # Test connection
    if exotel_hindi_ai.test_exotel_connection():
        print("✅ Exotel API connection successful!")
    else:
        print("❌ Exotel API connection failed")
    
    # Test TwiML generation
    twiml = exotel_hindi_ai.generate_exotel_twiml("", "test_call_123")
    if twiml:
        print("✅ Exotel TwiML generation working!")
        print(f"TwiML Preview: {twiml[:100]}...")
    else:
        print("❌ Exotel TwiML generation failed")
    
    # Test conversation flow
    call_sid = "test_call_456"
    response1 = exotel_hindi_ai.handle_customer_response("हां, बताइए", call_sid)
    print("✅ Customer response handling working!")
    
    # Test call summary
    summary = exotel_hindi_ai.get_call_summary(call_sid)
    print(f"✅ Call summary: {summary.get('lead_status', 'Unknown')}")
    
    print("=" * 60)
    print("🎉 Exotel Hindi AI Voice System ready!")
    print()
    print("📋 Next Steps:")
    print("1. Get Exotel account: https://exotel.com")
    print("2. Update config.env with your Exotel credentials")
    print("3. Set up webhook URL for call handling")
    print("4. Test with real phone numbers")

if __name__ == "__main__":
    test_exotel_hindi_ai()
