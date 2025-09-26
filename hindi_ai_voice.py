"""
Hindi AI Voice System
A complete AI voice agent that can speak Hindi and handle customer conversations
"""

import os
import json
import logging
from typing import Dict, List, Optional
from datetime import datetime
import azure.cognitiveservices.speech as speechsdk
from google.cloud import texttospeech
from google.cloud import speech
import openai
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HindiAIVoice:
    """Hindi AI Voice Agent for automated customer calls"""
    
    def __init__(self):
        """Initialize the Hindi AI Voice system"""
        # Load configuration
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.twilio_account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        self.twilio_auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        self.twilio_phone_number = os.getenv('TWILIO_PHONE_NUMBER')
        self.azure_speech_key = os.getenv('AZURE_SPEECH_KEY')
        self.azure_speech_region = os.getenv('AZURE_SPEECH_REGION')
        
        # Initialize clients
        self.openai_client = openai.OpenAI(api_key=self.openai_api_key)
        self.twilio_client = Client(self.twilio_account_sid, self.twilio_auth_token)
        
        # Hindi voice configuration
        self.hindi_voice_name = "hi-IN-MadhurNeural"  # Natural Hindi female voice
        self.hindi_language_code = "hi-IN"
        
        # Default Hindi script
        self.default_script = {
            "greeting": "नमस्ते! मैं सारा हूं ABC कंपनी से। क्या मैं आपसे बात कर सकती हूं?",
            "main_pitch": "मैं आपको हमारे नए प्रोडक्ट के बारे में बताने के लिए कॉल कर रही हूं। क्या आप 5 मिनट का समय दे सकते हैं?",
            "offer_details": "हमारा नया प्रोडक्ट आपके बिजनेस को 50% तक बढ़ा सकता है। क्या आप इसके बारे में और जानना चाहेंगे?",
            "objection_handling": "मैं समझती हूं। क्या आप चाहेंगे कि मैं आपको कुछ और जानकारी भेजूं?",
            "closing_positive": "शानदार! मैं आपको हमारे प्रीमियम पैकेज के बारे में बताती हूं...",
            "closing_negative": "कोई समस्या नहीं। आपका समय देने के लिए धन्यवाद। आपका दिन शुभ हो!",
            "callback_request": "क्या आप चाहेंगे कि मैं बाद में कॉल करूं?"
        }
        
        # Conversation state
        self.conversation_state = {}
        
    def text_to_hindi_speech(self, text: str) -> bytes:
        """Convert Hindi text to speech using Azure TTS"""
        try:
            # Configure Azure Speech
            speech_config = speechsdk.SpeechConfig(
                subscription=self.azure_speech_key, 
                region=self.azure_speech_region
            )
            speech_config.speech_synthesis_voice_name = self.hindi_voice_name
            speech_config.speech_synthesis_language = self.hindi_language_code
            
            # Create synthesizer
            synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
            
            # Synthesize speech
            result = synthesizer.speak_text_async(text).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                logger.info(f"Hindi TTS successful: {text[:50]}...")
                return result.audio_data
            else:
                logger.error(f"Hindi TTS failed: {result.reason}")
                return None
                
        except Exception as e:
            logger.error(f"Error in Hindi TTS: {str(e)}")
            return None
    
    def hindi_speech_to_text(self, audio_data: bytes) -> str:
        """Convert Hindi speech to text using Google Speech-to-Text"""
        try:
            # Configure Google Speech client
            client = speech.SpeechClient()
            
            # Configure recognition
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.MP3,
                sample_rate_hertz=16000,
                language_code=self.hindi_language_code,
                enable_automatic_punctuation=True,
                model="latest_long"
            )
            
            # Create audio object
            audio = speech.RecognitionAudio(content=audio_data)
            
            # Perform recognition
            response = client.recognize(config=config, audio=audio)
            
            if response.results:
                transcript = response.results[0].alternatives[0].transcript
                logger.info(f"Hindi STT successful: {transcript}")
                return transcript
            else:
                logger.warning("No speech detected in Hindi STT")
                return ""
                
        except Exception as e:
            logger.error(f"Error in Hindi STT: {str(e)}")
            return ""
    
    def generate_hindi_ai_response(self, customer_input: str, conversation_context: Dict) -> str:
        """Generate AI response in Hindi based on customer input"""
        try:
            # Prepare conversation context
            context = f"""
            You are Sarah, a professional Hindi-speaking sales representative from ABC Company.
            You are having a phone conversation with a potential customer.
            
            Customer's latest response: {customer_input}
            
            Conversation context: {json.dumps(conversation_context, ensure_ascii=False)}
            
            Your script options:
            - Greeting: {self.default_script['greeting']}
            - Main pitch: {self.default_script['main_pitch']}
            - Offer details: {self.default_script['offer_details']}
            - Objection handling: {self.default_script['objection_handling']}
            - Closing positive: {self.default_script['closing_positive']}
            - Closing negative: {self.default_script['closing_negative']}
            - Callback request: {self.default_script['callback_request']}
            
            Rules:
            1. Always respond in Hindi
            2. Be polite and professional
            3. Follow the conversation flow naturally
            4. If customer says yes/हां - move to offer details
            5. If customer says no/नहीं - handle objection or close politely
            6. If customer is not interested - close politely
            7. Keep responses concise (1-2 sentences)
            8. Use respectful Hindi language
            
            Generate appropriate Hindi response:
            """
            
            # Get AI response
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a professional Hindi-speaking sales representative. Always respond in Hindi."},
                    {"role": "user", "content": context}
                ],
                max_tokens=150,
                temperature=0.7
            )
            
            ai_response = response.choices[0].message.content.strip()
            logger.info(f"AI generated Hindi response: {ai_response}")
            return ai_response
            
        except Exception as e:
            logger.error(f"Error generating Hindi AI response: {str(e)}")
            return self.default_script['closing_negative']
    
    def make_hindi_ai_call(self, customer_phone: str, customer_name: str = "Customer") -> str:
        """Make an AI-powered Hindi call to customer"""
        try:
            # Create TwiML for Hindi AI call
            twiml_url = f"https://your-domain.com/hindi-ai-voice-handler?customer_name={customer_name}"
            
            # Make the call
            call = self.twilio_client.calls.create(
                to=customer_phone,
                from_=self.twilio_phone_number,
                url=twiml_url,
                record=True,  # Record the conversation
                status_callback='https://your-domain.com/call-status-callback',
                status_callback_event=['completed']
            )
            
            logger.info(f"Hindi AI call initiated to {customer_phone}: {call.sid}")
            return call.sid
            
        except Exception as e:
            logger.error(f"Error making Hindi AI call: {str(e)}")
            return None
    
    def handle_hindi_conversation(self, customer_speech: str, call_sid: str) -> str:
        """Handle ongoing Hindi conversation"""
        try:
            # Get or create conversation state
            if call_sid not in self.conversation_state:
                self.conversation_state[call_sid] = {
                    "step": "greeting",
                    "customer_responses": [],
                    "ai_responses": [],
                    "start_time": datetime.now().isoformat()
                }
            
            conversation = self.conversation_state[call_sid]
            conversation["customer_responses"].append(customer_speech)
            
            # Generate AI response
            ai_response = self.generate_hindi_ai_response(customer_speech, conversation)
            conversation["ai_responses"].append(ai_response)
            
            # Update conversation step based on customer response
            if any(word in customer_speech.lower() for word in ["हां", "yes", "ठीक", "अच्छा"]):
                conversation["step"] = "interested"
            elif any(word in customer_speech.lower() for word in ["नहीं", "no", "नहीं चाहिए"]):
                conversation["step"] = "not_interested"
            elif any(word in customer_speech.lower() for word in ["बाद में", "later", "समय नहीं"]):
                conversation["step"] = "callback"
            
            return ai_response
            
        except Exception as e:
            logger.error(f"Error handling Hindi conversation: {str(e)}")
            return self.default_script['closing_negative']
    
    def generate_call_summary(self, call_sid: str) -> Dict:
        """Generate call summary and review"""
        try:
            if call_sid not in self.conversation_state:
                return {"error": "No conversation data found"}
            
            conversation = self.conversation_state[call_sid]
            
            # Prepare conversation transcript
            transcript = ""
            for i, (customer, ai) in enumerate(zip(conversation["customer_responses"], conversation["ai_responses"])):
                transcript += f"Customer: {customer}\nAI: {ai}\n\n"
            
            # Generate AI review
            review_prompt = f"""
            Analyze this Hindi sales call conversation and provide a review in English:
            
            Transcript:
            {transcript}
            
            Please provide:
            1. Call outcome (interested/not_interested/callback_requested/no_answer)
            2. Customer sentiment (positive/neutral/negative)
            3. Key points discussed
            4. Follow-up needed (yes/no)
            5. Overall call quality (excellent/good/fair/poor)
            6. Recommendations for improvement
            
            Format as JSON.
            """
            
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a call quality analyst. Analyze sales calls and provide detailed reviews."},
                    {"role": "user", "content": review_prompt}
                ],
                max_tokens=300
            )
            
            review = response.choices[0].message.content.strip()
            
            # Calculate call duration
            start_time = datetime.fromisoformat(conversation["start_time"])
            duration = (datetime.now() - start_time).total_seconds()
            
            summary = {
                "call_sid": call_sid,
                "duration_seconds": int(duration),
                "conversation_steps": len(conversation["customer_responses"]),
                "transcript": transcript,
                "ai_review": review,
                "conversation_state": conversation["step"],
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"Call summary generated for {call_sid}")
            return summary
            
        except Exception as e:
            logger.error(f"Error generating call summary: {str(e)}")
            return {"error": str(e)}
    
    def update_script(self, new_script: Dict):
        """Update the Hindi conversation script"""
        self.default_script.update(new_script)
        logger.info("Hindi script updated")
    
    def get_script(self) -> Dict:
        """Get current Hindi script"""
        return self.default_script.copy()

# Global instance
hindi_ai_voice = HindiAIVoice()

def test_hindi_voice():
    """Test function for Hindi voice system"""
    print("Testing Hindi AI Voice System...")
    
    # Test TTS
    test_text = "नमस्ते! मैं सारा हूं ABC कंपनी से। आप कैसे हैं?"
    audio_data = hindi_ai_voice.text_to_hindi_speech(test_text)
    
    if audio_data:
        print("✅ Hindi TTS working!")
    else:
        print("❌ Hindi TTS failed")
    
    # Test AI response generation
    test_response = hindi_ai_voice.generate_hindi_ai_response("हां, बताइए", {})
    print(f"✅ AI Response: {test_response}")
    
    print("Hindi AI Voice System ready!")

if __name__ == "__main__":
    test_hindi_voice()
