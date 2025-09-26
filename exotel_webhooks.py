"""
Exotel Webhook Handler for Hindi AI Voice System
Handles incoming calls and manages Vodafone Idea conversations
"""

from flask import Flask, request, Response
import logging
import json
from datetime import datetime
from exotel_hindi_ai import exotel_hindi_ai

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

@app.route('/exotel-webhook', methods=['POST', 'GET'])
def handle_exotel_webhook():
    """Handle Exotel webhook for Hindi AI calls"""
    try:
        # Get call parameters
        call_sid = request.form.get('CallSid') or request.args.get('call_sid', '')
        customer_name = request.form.get('customer_name') or request.args.get('customer_name', 'Customer')
        
        # Get speech input - try multiple possible fields for Hindi speech recognition
        customer_input = (
            request.form.get('SpeechResult') or 
            request.form.get('TranscriptionText') or 
            request.form.get('Transcription') or 
            request.form.get('Speech') or
            request.args.get('speech_result', '')
        )
        
        step = request.args.get('step', 'greeting')
        
        # Log all form data for debugging
        logger.info(f"Form data: {dict(request.form)}")
        logger.info(f"Args data: {dict(request.args)}")
        
        logger.info(f"Exotel webhook received: CallSid={call_sid}, Customer={customer_name}, Input={customer_input}")
        
        # Handle customer response if provided
        if customer_input:
            twiml = exotel_hindi_ai.handle_customer_response(customer_input, call_sid)
        else:
            # Generate initial TwiML
            twiml = exotel_hindi_ai.generate_exotel_twiml("", call_sid)
        
        return Response(twiml, mimetype='text/xml')
        
    except Exception as e:
        logger.error(f"Error in Exotel webhook: {str(e)}")
        error_twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="woman" language="hi-IN">क्षमा करें, तकनीकी समस्या है।</Say>
    <Hangup/>
</Response>"""
        return Response(error_twiml, mimetype='text/xml')

@app.route('/exotel-call-status', methods=['POST'])
def handle_call_status():
    """Handle Exotel call status updates"""
    try:
        call_sid = request.form.get('CallSid')
        call_status = request.form.get('CallStatus')
        call_duration = request.form.get('CallDuration', '0')
        recording_url = request.form.get('RecordingUrl', '')
        
        logger.info(f"Call status update: {call_sid} - {call_status} - Duration: {call_duration}s")
        
        if call_status == 'completed':
            # Generate call summary
            summary = exotel_hindi_ai.get_call_summary(call_sid)
            
            # Log the call data
            call_data = {
                'call_sid': call_sid,
                'status': call_status,
                'duration': call_duration,
                'recording_url': recording_url,
                'summary': summary,
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info(f"Call completed: {json.dumps(call_data, indent=2)}")
            
            # You can save this to your database here
            # save_exotel_call_to_database(call_data)
        
        return Response('OK', status=200)
        
    except Exception as e:
        logger.error(f"Error in call status callback: {str(e)}")
        return Response('Error', status=500)

@app.route('/exotel-test', methods=['GET'])
def test_exotel_system():
    """Test endpoint for Exotel Hindi AI system"""
    try:
        # Test connection
        connection_ok = exotel_hindi_ai.test_exotel_connection()
        
        # Test TwiML generation
        twiml = exotel_hindi_ai.generate_exotel_twiml("", "test_call")
        
        result = {
            'status': 'success',
            'exotel_connection': connection_ok,
            'twiml_generation': twiml is not None,
            'script': exotel_hindi_ai.vodafone_script
        }
        
        return Response(json.dumps(result, indent=2), mimetype='application/json')
        
    except Exception as e:
        logger.error(f"Error in Exotel test: {str(e)}")
        return Response(json.dumps({'error': str(e)}), status=500)

@app.route('/exotel-calls', methods=['GET'])
def get_exotel_calls():
    """Get all Exotel call history"""
    try:
        calls = []
        for call_sid, conversation in exotel_hindi_ai.conversation_state.items():
            call_data = {
                'call_sid': call_sid,
                'start_time': conversation.get('start_time'),
                'step': conversation.get('step'),
                'responses_count': len(conversation.get('customer_responses', [])),
                'last_response': conversation.get('customer_responses', [''])[-1] if conversation.get('customer_responses') else '',
                'ai_responses': conversation.get('ai_responses', [])
            }
            calls.append(call_data)
        
        return Response(json.dumps(calls, indent=2), mimetype='application/json')
        
    except Exception as e:
        logger.error(f"Error getting Exotel calls: {str(e)}")
        return Response(json.dumps({'error': str(e)}), status=500)

if __name__ == '__main__':
    print("Starting Exotel Hindi AI Webhook Server...")
    print("Available endpoints:")
    print("- POST/GET /exotel-webhook - Handle incoming calls")
    print("- POST /exotel-call-status - Handle call status updates")
    print("- GET /exotel-test - Test Exotel system")
    print("- GET /exotel-calls - Get call history")
    
    app.run(host='0.0.0.0', port=5002, debug=True)
