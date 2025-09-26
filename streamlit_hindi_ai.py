"""
Streamlit Hindi AI Voice System Demo
Interactive web app for Vodafone Idea Hindi AI Voice System
"""

import streamlit as st
import requests
import json
import time
from datetime import datetime
import pandas as pd

# Page configuration
st.set_page_config(
    page_title="Vodafone Idea Hindi AI Voice System",
    page_icon="🇮🇳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .feature-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .success-message {
        background-color: #d4edda;
        color: #155724;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #c3e6cb;
    }
    .error-message {
        background-color: #f8d7da;
        color: #721c24;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #f5c6cb;
    }
</style>
""", unsafe_allow_html=True)

# Main header
st.markdown('<h1 class="main-header">🇮🇳 Vodafone Idea Hindi AI Voice System</h1>', unsafe_allow_html=True)

# Sidebar
st.sidebar.title("🎛️ Control Panel")
st.sidebar.markdown("---")

# Server status
st.sidebar.subheader("📡 Server Status")
server_url = st.sidebar.text_input("Server URL", value="http://localhost:5000", help="Enter your server URL")

# Test server connection
if st.sidebar.button("🔍 Test Connection"):
    try:
        response = requests.get(f"{server_url}/api/hindi-ai/test", timeout=5)
        if response.status_code == 200:
            st.sidebar.success("✅ Server Connected")
        else:
            st.sidebar.error("❌ Server Error")
    except:
        st.sidebar.error("❌ Cannot Connect")

st.sidebar.markdown("---")

# Main content
tab1, tab2, tab3, tab4 = st.tabs(["🎯 Demo", "📋 Script", "📞 Make Call", "📊 Analytics"])

with tab1:
    st.header("🎯 Hindi AI System Demo")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🤖 System Testing")
        
        if st.button("🧪 Test Hindi AI System", type="primary"):
            with st.spinner("Testing Hindi AI system..."):
                try:
                    response = requests.get(f"{server_url}/api/hindi-ai/test", timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        
                        st.markdown('<div class="success-message">', unsafe_allow_html=True)
                        st.success("✅ Hindi AI System Test Successful!")
                        st.write(f"**AI Response:** {data.get('ai_response', 'No response')}")
                        st.write(f"**TTS Status:** {'✅ Working' if data.get('tts_working') else '❌ Failed'}")
                        st.markdown('</div>', unsafe_allow_html=True)
                    else:
                        st.error(f"❌ Test failed: {response.status_code}")
                except Exception as e:
                    st.error(f"❌ Connection error: {str(e)}")
        
        st.subheader("📱 System Status")
        
        # Status indicators
        col1_1, col1_2, col1_3 = st.columns(3)
        
        with col1_1:
            st.metric("Hindi TTS", "✅ Ready", "Active")
        
        with col1_2:
            st.metric("AI Response", "✅ Active", "Working")
        
        with col1_3:
            st.metric("Exotel Integration", "✅ Connected", "Ready")
    
    with col2:
        st.subheader("🎬 Demo Features")
        
        features = [
            "✅ Professional Vodafone Idea Script",
            "✅ Natural Hindi Voice (hi-IN)",
            "✅ Complete Conversation Flow",
            "✅ Lead Qualification System",
            "✅ Call Recording & Analysis",
            "✅ Real-time Dashboard",
            "✅ Admin Management Panel"
        ]
        
        for feature in features:
            st.write(feature)
        
        st.subheader("📋 Quick Demo Steps")
        st.write("""
        1. **Test System** - Click the test button above
        2. **View Script** - Go to Script tab
        3. **Make Call** - Go to Make Call tab
        4. **View Analytics** - Go to Analytics tab
        """)

with tab2:
    st.header("📋 Vodafone Idea Hindi Script")
    
    # Load and display script
    if st.button("📥 Load Current Script"):
        try:
            response = requests.get(f"{server_url}/api/hindi-ai/script", timeout=5)
            if response.status_code == 200:
                script = response.json()
                
                st.success("✅ Script loaded successfully!")
                
                # Display script sections
                for key, value in script.items():
                    st.subheader(f"📝 {key.replace('_', ' ').title()}")
                    st.text_area(f"{key}", value=value, height=100, key=f"script_{key}")
                
                # Save script button
                if st.button("💾 Save Script Changes"):
                    script_data = {}
                    for key in script.keys():
                        script_data[key] = st.session_state.get(f"script_{key}", script[key])
                    
                    save_response = requests.post(
                        f"{server_url}/api/hindi-ai/script",
                        json=script_data,
                        headers={'Content-Type': 'application/json'}
                    )
                    
                    if save_response.status_code == 200:
                        st.success("✅ Script updated successfully!")
                    else:
                        st.error("❌ Failed to update script")
            else:
                st.error("❌ Failed to load script")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
    
    # Default script display
    st.subheader("📖 Default Vodafone Idea Script")
    
    default_script = {
        "greeting": "आप Vodafone Idea से बोल रहे हैं, मैं सारा बात कर रही हूँ। क्या मैं आपसे 2 मिनट बात कर सकती हूँ?",
        "main_offer": "सर/मैडम, अब हम प्रीपेड ग्राहकों को पोस्टपेड कनेक्शन दे रहे हैं... आप अपनी पूरी फैमिली के लिए सिर्फ ₹999 में 5 पोस्टपेड कनेक्शन ले सकते हैं...",
        "prime_benefit": "आप मूवीज़ और टीवी शोज़ तो देखते ही होंगे... तो हम आपको 1 साल के लिए Amazon Prime सब्सक्रिप्शन मुफ़्त देंगे...",
        "closing_question": "क्या आप इस ऑफर का लाभ लेना चाहेंगे?"
    }
    
    for key, value in default_script.items():
        st.subheader(f"📝 {key.replace('_', ' ').title()}")
        st.text_area(f"Default {key}", value=value, height=100, disabled=True)

with tab3:
    st.header("📞 Make Hindi AI Call")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📱 Call Details")
        
        customer_name = st.text_input("Customer Name", value="Demo Customer", help="Enter customer name")
        customer_phone = st.text_input("Phone Number", value="+919876543210", help="Enter phone number with country code")
        
        if st.button("📞 Start Vodafone Idea AI Call", type="primary"):
            if customer_phone:
                with st.spinner("Initiating Hindi AI call..."):
                    try:
                        call_data = {
                            "name": customer_name,
                            "phone": customer_phone
                        }
                        
                        response = requests.post(
                            f"{server_url}/api/hindi-ai/call",
                            json=call_data,
                            headers={'Content-Type': 'application/json'},
                            timeout=10
                        )
                        
                        if response.status_code == 200:
                            data = response.json()
                            
                            st.markdown('<div class="success-message">', unsafe_allow_html=True)
                            st.success("✅ Hindi AI Call Initiated!")
                            st.write(f"**Call ID:** {data.get('call_sid', 'No ID')}")
                            st.write(f"**Message:** {data.get('message', 'No message')}")
                            st.markdown('</div>', unsafe_allow_html=True)
                            
                            # Store call info in session
                            st.session_state['last_call'] = {
                                'call_sid': data.get('call_sid'),
                                'customer_name': customer_name,
                                'customer_phone': customer_phone,
                                'timestamp': datetime.now().isoformat()
                            }
                        else:
                            st.error(f"❌ Call failed: {response.status_code}")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
            else:
                st.error("❌ Please enter a phone number")
    
    with col2:
        st.subheader("📊 Call Simulation")
        
        if st.button("🎬 Simulate Call Flow"):
            st.info("🎯 Simulating Vodafone Idea conversation...")
            
            # Simulate conversation steps
            steps = [
                "AI: आप Vodafone Idea से बोल रहे हैं, मैं सारा बात कर रही हूँ।",
                "Customer: हां, बताइए",
                "AI: सर/मैडम, अब हम प्रीपेड ग्राहकों को पोस्टपेड कनेक्शन दे रहे हैं...",
                "Customer: हां, सुनिए",
                "AI: आप मूवीज़ और टीवी शोज़ तो देखते ही होंगे...",
                "Customer: अच्छा लग रहा है",
                "AI: क्या आप इस ऑफर का लाभ लेना चाहेंगे?",
                "Customer: हां, मैं यह ऑफर लेना चाहता हूं",
                "AI: बहुत अच्छा! मैं आपके लिए इस ऑफर को एक्टिवेट कर देती हूं।"
            ]
            
            for i, step in enumerate(steps):
                time.sleep(1)
                if "AI:" in step:
                    st.success(step)
                else:
                    st.info(step)
            
            st.success("🎉 Call simulation completed!")

with tab4:
    st.header("📊 Call Analytics")
    
    # Load call history
    if st.button("📥 Load Call History"):
        try:
            response = requests.get(f"{server_url}/api/hindi-ai/calls", timeout=5)
            if response.status_code == 200:
                calls = response.json()
                
                if calls:
                    st.success(f"✅ Loaded {len(calls)} calls")
                    
                    # Create DataFrame
                    df_data = []
                    for call in calls:
                        df_data.append({
                            'Call ID': call.get('call_sid', '')[:8] + '...',
                            'Start Time': call.get('start_time', ''),
                            'Status': call.get('step', ''),
                            'Responses': call.get('responses_count', 0),
                            'Last Response': call.get('last_response', '')[:50] + '...' if call.get('last_response') else 'N/A'
                        })
                    
                    df = pd.DataFrame(df_data)
                    st.dataframe(df, use_container_width=True)
                    
                    # Summary metrics
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Total Calls", len(calls))
                    
                    with col2:
                        completed_calls = len([c for c in calls if c.get('step') in ['closing_positive', 'closing_negative']])
                        st.metric("Completed", completed_calls)
                    
                    with col3:
                        interested_calls = len([c for c in calls if c.get('step') == 'closing_positive'])
                        st.metric("Interested", interested_calls)
                    
                    with col4:
                        if len(calls) > 0:
                            success_rate = (interested_calls / len(calls)) * 100
                            st.metric("Success Rate", f"{success_rate:.1f}%")
                else:
                    st.info("📭 No calls found")
            else:
                st.error("❌ Failed to load call history")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
    
    # Demo analytics
    st.subheader("📈 Demo Analytics")
    
    # Sample data for demo
    sample_data = {
        'Date': ['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-01-05'],
        'Calls Made': [25, 30, 28, 35, 32],
        'Interested': [8, 12, 10, 15, 11],
        'Success Rate': [32, 40, 36, 43, 34]
    }
    
    df_demo = pd.DataFrame(sample_data)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Call Volume")
        st.line_chart(df_demo.set_index('Date')['Calls Made'])
    
    with col2:
        st.subheader("📈 Success Rate")
        st.line_chart(df_demo.set_index('Date')['Success Rate'])

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>🇮🇳 Vodafone Idea Hindi AI Voice System | Built with Streamlit</p>
    <p>Ready for production use with Exotel integration</p>
</div>
""", unsafe_allow_html=True)
