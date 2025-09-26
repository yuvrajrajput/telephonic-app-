"""
AI Services module for Telephonic App
Handles OpenAI integration for transcription and summarization
"""

import logging
import openai
from typing import Dict, Optional, List
import json
import os

class AIServices:
    def __init__(self, api_key: str):
        self.client = openai.OpenAI(api_key=api_key)
        
    def transcribe_audio(self, audio_file_path: str) -> Optional[str]:
        """
        Transcribe audio file using OpenAI Whisper API
        
        Args:
            audio_file_path: Path to the audio file
            
        Returns:
            Transcribed text or None if failed
        """
        try:
            with open(audio_file_path, 'rb') as audio_file:
                transcript = self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    response_format="text"
                )
                
            logging.info(f"Audio transcribed successfully: {audio_file_path}")
            return transcript
            
        except Exception as e:
            logging.error(f"Failed to transcribe audio {audio_file_path}: {str(e)}")
            return None
            
    def generate_call_summary(self, transcription: str, call_context: Dict = None) -> Dict:
        """
        Generate AI summary of the call using GPT
        
        Args:
            transcription: The transcribed text of the call
            call_context: Additional context about the call
            
        Returns:
            Dictionary with summary, outcome, and key points
        """
        try:
            # Prepare the prompt for call analysis
            prompt = f"""
            Analyze the following phone call transcription and provide a structured summary.
            
            Call Context: {json.dumps(call_context or {})}
            
            Transcription:
            {transcription}
            
            Please provide a JSON response with the following structure:
            {{
                "outcome": "interested|not_interested|follow_up|no_answer|busy",
                "key_points": [
                    "List of important points discussed"
                ],
                "summary": "Brief summary of the call",
                "next_steps": "Recommended next actions",
                "sentiment": "positive|neutral|negative",
                "product_interest": "high|medium|low|none",
                "objections": [
                    "List of any objections raised"
                ],
                "follow_up_date": "YYYY-MM-DD or null"
            }}
            """
            
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert call analyst. Analyze phone call transcriptions and provide structured summaries for sales teams."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            # Parse the JSON response
            summary_text = response.choices[0].message.content
            summary_data = json.loads(summary_text)
            
            logging.info("Call summary generated successfully")
            return summary_data
            
        except json.JSONDecodeError as e:
            logging.error(f"Failed to parse AI summary JSON: {str(e)}")
            return self._fallback_summary(transcription)
        except Exception as e:
            logging.error(f"Failed to generate call summary: {str(e)}")
            return self._fallback_summary(transcription)
            
    def _fallback_summary(self, transcription: str) -> Dict:
        """Fallback summary when AI fails"""
        return {
            "outcome": "unknown",
            "key_points": ["Call completed - manual review required"],
            "summary": "AI analysis failed. Manual review required.",
            "next_steps": "Review call recording and update manually",
            "sentiment": "neutral",
            "product_interest": "unknown",
            "objections": [],
            "follow_up_date": None
        }
        
    def generate_faq_suggestions(self, customer_question: str, product_info: str = None) -> List[str]:
        """
        Generate FAQ suggestions based on customer questions
        
        Args:
            customer_question: The question asked by the customer
            product_info: Information about the product/service
            
        Returns:
            List of suggested FAQ responses
        """
        try:
            prompt = f"""
            Based on the customer's question, provide 3-5 helpful FAQ responses.
            
            Customer Question: {customer_question}
            Product/Service Info: {product_info or "General telephonic service"}
            
            Provide responses in a JSON array format:
            ["Response 1", "Response 2", "Response 3"]
            """
            
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a helpful customer service assistant. Provide clear, concise FAQ responses."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=500
            )
            
            suggestions_text = response.choices[0].message.content
            suggestions = json.loads(suggestions_text)
            
            return suggestions if isinstance(suggestions, list) else [suggestions_text]
            
        except Exception as e:
            logging.error(f"Failed to generate FAQ suggestions: {str(e)}")
            return ["I'll help you with that. Let me get more information for you."]
            
    def analyze_sentiment(self, text: str) -> Dict:
        """
        Analyze sentiment of text
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with sentiment analysis
        """
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Analyze the sentiment of the given text and provide a JSON response with sentiment, confidence, and emotions."},
                    {"role": "user", "content": f"Analyze sentiment: {text}"}
                ],
                temperature=0.1,
                max_tokens=200
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            logging.error(f"Failed to analyze sentiment: {str(e)}")
            return {
                "sentiment": "neutral",
                "confidence": 0.5,
                "emotions": ["unknown"]
            }
            
    def extract_key_information(self, transcription: str) -> Dict:
        """
        Extract key information from call transcription
        
        Args:
            transcription: The transcribed text
            
        Returns:
            Dictionary with extracted information
        """
        try:
            prompt = f"""
            Extract key information from this call transcription:
            
            {transcription}
            
            Provide a JSON response with:
            {{
                "customer_name": "extracted name or null",
                "phone_number": "extracted phone number or null",
                "email": "extracted email or null",
                "company": "extracted company name or null",
                "products_discussed": ["list of products mentioned"],
                "pricing_discussed": "yes/no",
                "decision_maker": "yes/no/unknown",
                "budget_mentioned": "amount or null",
                "timeline": "mentioned timeline or null"
            }}
            """
            
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert at extracting structured information from conversations."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=500
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            logging.error(f"Failed to extract key information: {str(e)}")
            return {
                "customer_name": None,
                "phone_number": None,
                "email": None,
                "company": None,
                "products_discussed": [],
                "pricing_discussed": "no",
                "decision_maker": "unknown",
                "budget_mentioned": None,
                "timeline": None
            }

