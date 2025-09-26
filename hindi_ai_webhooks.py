"""
Hindi AI Voice Webhooks for Twilio Integration
Handles incoming calls and manages Hindi AI conversations
"""

from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse
import logging
import json
from datetime import datetime
from hindi_ai_voice import hindi_ai_voice

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

@app.route('/hindi-ai-voice-handler', methods=['POST'])
def handle_hindi_ai_call():
    """Handle incoming Hindi AI call"""
    try:
        # Get call parameters
        call_sid = request.form.get('CallSid')
        customer_name = request.form.get('customer_name', 'Customer')
        
        logger.info(f"Hindi AI call started: {call_sid} for {customer_name}")
        
        # Create TwiML response
        response = VoiceResponse()
        
        # Initial greeting in Hindi
        greeting = hindi_ai_voice.default_script['greeting']
        response.say(greeting, language='hi-IN', voice='woman')
        
        # Gather customer response
        gather = response.gather(
            input='speech',
            language='hi-IN',
            speech_timeout=3,
            timeout=10,
            action=f'/hindi-ai-response?call_sid={call_sid}',
            method='POST'
        )
        
        # Fallback if no response
        response.say("मैं आपकी प्रतिक्रिया नहीं सुन सकी। कृपया फिर से बोलें।", language='hi-IN')
        response.redirect(f'/hindi-ai-response?call_sid={call_sid}')
        
        return Response(str(response), mimetype='text/xml')
        
    except Exception as e:
        logger.error(f"Error in Hindi AI call handler: {str(e)}")
        response = VoiceResponse()
        response.say("क्षमा करें, तकनीकी समस्या है। कृपया बाद में कॉल करें।", language='hi-IN')
        return Response(str(response), mimetype='text/xml')

@app.route('/hindi-ai-response', methods=['POST'])
def handle_hindi_ai_response():
    """Handle customer response in Hindi AI call"""
    try:
        call_sid = request.form.get('call_sid')
        speech_result = request.form.get('SpeechResult', '')
        
        logger.info(f"Customer response for {call_sid}: {speech_result}")
        
        # Handle the conversation
        ai_response = hindi_ai_voice.handle_hindi_conversation(speech_result, call_sid)
        
        # Create TwiML response
        response = VoiceResponse()
        
        # Speak AI response
        response.say(ai_response, language='hi-IN', voice='woman')
        
        # Check if conversation should continue
        conversation = hindi_ai_voice.conversation_state.get(call_sid, {})
        step = conversation.get('step', 'greeting')
        
        if step in ['interested', 'callback']:
            # Continue conversation
            gather = response.gather(
                input='speech',
                language='hi-IN',
                speech_timeout=3,
                timeout=10,
                action=f'/hindi-ai-response?call_sid={call_sid}',
                method='POST'
            )
            
            # Fallback
            response.say("क्या आप कुछ और कहना चाहते हैं?", language='hi-IN')
            response.redirect(f'/hindi-ai-response?call_sid={call_sid}')
            
        else:
            # End conversation
            closing = hindi_ai_voice.default_script['closing_negative']
            response.say(closing, language='hi-IN', voice='woman')
            response.hangup()
        
        return Response(str(response), mimetype='text/xml')
        
    except Exception as e:
        logger.error(f"Error in Hindi AI response handler: {str(e)}")
        response = VoiceResponse()
        response.say("क्षमा करें, तकनीकी समस्या है।", language='hi-IN')
        response.hangup()
        return Response(str(response), mimetype='text/xml')

@app.route('/call-status-callback', methods=['POST'])
def handle_call_status():
    """Handle call status updates"""
    try:
        call_sid = request.form.get('CallSid')
        call_status = request.form.get('CallStatus')
        call_duration = request.form.get('CallDuration', '0')
        recording_url = request.form.get('RecordingUrl', '')
        
        logger.info(f"Call status update: {call_sid} - {call_status} - Duration: {call_duration}s")
        
        if call_status == 'completed':
            # Generate call summary
            summary = hindi_ai_voice.generate_call_summary(call_sid)
            
            # Save call data (you can integrate with your database here)
            call_data = {
                'call_sid': call_sid,
                'status': call_status,
                'duration': call_duration,
                'recording_url': recording_url,
                'summary': summary,
                'timestamp': datetime.now().isoformat()
            }
            
            # Log the call data
            logger.info(f"Call completed: {json.dumps(call_data, indent=2)}")
            
            # You can save this to your database here
            # save_hindi_ai_call_to_database(call_data)
        
        return Response('OK', status=200)
        
    except Exception as e:
        logger.error(f"Error in call status callback: {str(e)}")
        return Response('Error', status=500)

@app.route('/hindi-ai-test', methods=['GET'])
def test_hindi_ai():
    """Test endpoint for Hindi AI system"""
    try:
        # Test TTS
        test_text = "नमस्ते! मैं सारा हूं ABC कंपनी से।"
        audio_data = hindi_ai_voice.text_to_hindi_speech(test_text)
        
        # Test AI response
        test_response = hindi_ai_voice.generate_hindi_ai_response("हां, बताइए", {})
        
        result = {
            'status': 'success',
            'tts_working': audio_data is not None,
            'ai_response': test_response,
            'script': hindi_ai_voice.get_script()
        }
        
        return Response(json.dumps(result, indent=2), mimetype='application/json')
        
    except Exception as e:
        logger.error(f"Error in Hindi AI test: {str(e)}")
        return Response(json.dumps({'error': str(e)}), status=500)

@app.route('/hindi-ai-script', methods=['GET', 'POST'])
def manage_hindi_script():
    """Manage Hindi conversation script"""
    try:
        if request.method == 'GET':
            # Return current script
            script = hindi_ai_voice.get_script()
            return Response(json.dumps(script, indent=2, ensure_ascii=False), mimetype='application/json')
        
        elif request.method == 'POST':
            # Update script
            new_script = request.get_json()
            hindi_ai_voice.update_script(new_script)
            
            return Response(json.dumps({'status': 'success', 'message': 'Script updated'}), mimetype='application/json')
        
    except Exception as e:
        logger.error(f"Error managing Hindi script: {str(e)}")
        return Response(json.dumps({'error': str(e)}), status=500)

@app.route('/hindi-ai-calls', methods=['GET'])
def get_hindi_ai_calls():
    """Get all Hindi AI call history"""
    try:
        # This would typically fetch from your database
        # For now, return conversation states
        calls = []
        for call_sid, conversation in hindi_ai_voice.conversation_state.items():
            call_data = {
                'call_sid': call_sid,
                'start_time': conversation.get('start_time'),
                'step': conversation.get('step'),
                'responses_count': len(conversation.get('customer_responses', [])),
                'last_response': conversation.get('customer_responses', [''])[-1] if conversation.get('customer_responses') else ''
            }
            calls.append(call_data)
        
        return Response(json.dumps(calls, indent=2), mimetype='application/json')
        
    except Exception as e:
        logger.error(f"Error getting Hindi AI calls: {str(e)}")
        return Response(json.dumps({'error': str(e)}), status=500)

if __name__ == '__main__':
    print("Starting Hindi AI Voice Webhooks Server...")
    print("Available endpoints:")
    print("- POST /hindi-ai-voice-handler - Handle incoming calls")
    print("- POST /hindi-ai-response - Handle customer responses")
    print("- POST /call-status-callback - Handle call status updates")
    print("- GET /hindi-ai-test - Test Hindi AI system")
    print("- GET/POST /hindi-ai-script - Manage conversation script")
    print("- GET /hindi-ai-calls - Get call history")
    
    app.run(host='0.0.0.0', port=5001, debug=True)
