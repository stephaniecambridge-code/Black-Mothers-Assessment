import streamlit as st
import pandas as pd
import os
import json
from datetime import datetime
import hashlib
import anthropic

# Initialize Anthropic client - REPLACE WITH YOUR API KEY
ANTHROPIC_API_KEY = st.secrets["ANTHROPIC_API_KEY"]
client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# File paths
RESPONSES_FILE = "assessment_responses.csv"
PROGRESS_FILE = "user_progress.json"

# Initialize session state
if 'page' not in st.session_state:
    st.session_state.page = 0
if 'responses' not in st.session_state:
    st.session_state.responses = {}
if 'user_code' not in st.session_state:
    st.session_state.user_code = None

def generate_user_code(email):
    """Generate a unique code for the user"""
    timestamp = datetime.now().isoformat()
    return hashlib.md5(f"{email}{timestamp}".encode()).hexdigest()[:8].upper()

def save_progress():
    """Save user progress to file"""
    if st.session_state.user_code:
        progress_data = {}
        if os.path.exists(PROGRESS_FILE):
            with open(PROGRESS_FILE, 'r') as f:
                progress_data = json.load(f)
        
        progress_data[st.session_state.user_code] = {
            'page': st.session_state.page,
            'responses': st.session_state.responses,
            'timestamp': datetime.now().isoformat()
        }
        
        with open(PROGRESS_FILE, 'w') as f:
            json.dump(progress_data, f)

def load_progress(code):
    """Load user progress from file"""
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, 'r') as f:
            progress_data = json.load(f)
            if code in progress_data:
                return progress_data[code]
    return None

def save_to_csv():
    """Save responses to CSV file"""
    data = st.session_state.responses.copy()
    data['user_code'] = st.session_state.user_code
    data['completion_date'] = datetime.now().isoformat()
    
    df = pd.DataFrame([data])
    
    if os.path.exists(RESPONSES_FILE):
        existing_df = pd.read_csv(RESPONSES_FILE)
        df = pd.concat([existing_df, df], ignore_index=True)
    
    df.to_csv(RESPONSES_FILE, index=False)

def generate_ai_summary(responses):
    """Generate personalized summary using Claude API"""
    prompt = f"""Based on the following assessment responses from a Black pregnant mother, generate a warm, personalized summary of her needs and suggest what features would be most helpful for her. Be empathetic and specific.

Assessment Responses:
{json.dumps(responses, indent=2)}

Please provide:
1. A brief summary of her current stage and main challenges
2. Top 3-5 features that would most benefit her based on her responses
3. A warm, encouraging message

Keep the tone supportive and culturally affirming."""

    try:
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        return message.content[0].text
    except Exception as e:
        return f"Thank you for completing the assessment! We're analyzing your responses and will use them to build features that meet your needs. We'll notify you at {responses.get('email', 'your email')} when the app is ready!"

# Page content
def welcome_page():
    st.title("🤰🏾 Black Mothers Holistic Pregnancy Assessment")
    st.markdown("""
    ### Welcome, Sister! 
    
    We're building a comprehensive holistic app specifically for Black pregnant mothers, 
    and we need YOUR voice to make it amazing!
    
    This assessment will help us understand:
    - What resources you're currently using (or missing)
    - What holistic support you need most
    - What would make your pregnancy journey easier and more empowering
    
    **⏱️ Time:** About 5-10 minutes
    
    **📝 Your privacy matters:** Your responses are confidential and will only be used 
    to build better resources for our community.
    
    **💾 Save your progress:** You'll get a unique code to save and come back anytime!
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🚀 Start Assessment", use_container_width=True):
            st.session_state.page = 1
            st.rerun()
    
    with col2:
        st.text_input("Have a code? Resume here:", key="resume_code")
        if st.button("📂 Load Progress", use_container_width=True):
            if st.session_state.resume_code:
                progress = load_progress(st.session_state.resume_code.upper())
                if progress:
                    st.session_state.user_code = st.session_state.resume_code.upper()
                    st.session_state.page = progress['page']
                    st.session_state.responses = progress['responses']
                    st.success("Progress loaded! Continuing where you left off...")
                    st.rerun()
                else:
                    st.error("Code not found. Please check and try again.")

def demographics_page():
    st.title("About You")
    st.progress(1/8)
    
    st.session_state.responses['age_range'] = st.selectbox(
        "What's your age range?",
        ["18-24", "25-29", "30-34", "35-39", "40+"],
        index=None
    )
    
    st.session_state.responses['location_state'] = st.text_input(
        "What state do you live in?",
        value=st.session_state.responses.get('location_state', '')
    )
    
    st.session_state.responses['pregnancy_status'] = st.radio(
        "Where are you in your journey?",
        ["First Trimester (1-12 weeks)", "Second Trimester (13-26 weeks)", 
         "Third Trimester (27-40 weeks)", "Postpartum (after birth)", 
         "Trying to conceive"]
    )
    
    st.session_state.responses['previous_pregnancies'] = st.radio(
        "Is this your first pregnancy?",
        ["Yes, first pregnancy", "No, I have other children"]
    )

def current_resources_page():
    st.title("Current Resources & Apps")
    st.progress(2/8)
    
    st.session_state.responses['current_apps'] = st.multiselect(
        "What pregnancy/parenting apps do you currently use? (Select all that apply)",
        ["What to Expect", "BabyCenter", "The Bump", "Ovia", "Glow", 
         "Pregnancy+", "Irth", "Mae", "Wolomi", "None", "Other"]
    )
    
    if "Other" in st.session_state.responses.get('current_apps', []):
        st.session_state.responses['other_apps'] = st.text_input(
            "Please specify other apps:",
            value=st.session_state.responses.get('other_apps', '')
        )
    
    st.session_state.responses['app_satisfaction'] = st.slider(
        "How satisfied are you with current pregnancy apps?",
        1, 5, 3,
        help="1 = Very Unsatisfied, 5 = Very Satisfied"
    )
    
    st.session_state.responses['main_gaps'] = st.text_area(
        "What are the biggest gaps you're experiencing with current apps/resources?",
        value=st.session_state.responses.get('main_gaps', ''),
        height=100
    )

def nutrition_wellness_page():
    st.title("Nutrition & Wellness Needs")
    st.progress(3/8)
    
    st.session_state.responses['nutrition_needs'] = st.multiselect(
        "What nutrition support would be most helpful? (Select all that apply)",
        ["Healthy meal plans for pregnancy", 
         "Recipes for common pregnancy symptoms (nausea, etc.)",
         "Culturally relevant food options",
         "Nutrition tracking",
         "Supplement guidance",
         "Gestational diabetes meal planning",
         "Budget-friendly healthy eating tips"]
    )
    
    st.session_state.responses['exercise_needs'] = st.multiselect(
        "What exercise/movement support would you want? (Select all that apply)",
        ["Trimester-specific workout videos",
         "Prenatal yoga",
         "Pelvic floor exercises",
         "Walking/movement tracking",
         "Postpartum recovery exercises",
         "Exercise safety guidelines",
         "None - I'm not interested in exercise content"]
    )
    
    st.session_state.responses['wellness_priority'] = st.radio(
        "Which wellness area is your top priority?",
        ["Mental health support", "Physical fitness", "Nutrition", 
         "Sleep quality", "Stress management", "All are equally important"]
    )

def birth_preparation_page():
    st.title("Birth Preparation & Education")
    st.progress(4/8)
    
    st.session_state.responses['birth_preferences'] = st.multiselect(
        "What birth options are you interested in learning about? (Select all that apply)",
        ["Natural/unmedicated birth",
         "Hospital birth with epidural",
         "Home birth",
         "Birth center",
         "Water birth",
         "C-section preparation",
         "VBAC (Vaginal birth after cesarean)",
         "Not sure yet"]
    )
    
    st.session_state.responses['birth_education'] = st.multiselect(
        "What birth education topics matter most to you? (Select all that apply)",
        ["Pain management techniques",
         "Labor stages and what to expect",
         "Birth plan creation",
         "Partner/support person involvement",
         "Advocating for yourself in medical settings",
         "Understanding interventions and options",
         "Cultural birth practices",
         "Reducing bias and discrimination"]
    )
    
    st.session_state.responses['doula_interest'] = st.radio(
        "Are you interested in doula support?",
        ["Yes, already working with one", 
         "Yes, but need help finding one",
         "Maybe, want to learn more",
         "No"]
    )

def baby_preparation_page():
    st.title("Baby Preparation & Products")
    st.progress(5/8)
    
    st.session_state.responses['product_priorities'] = st.multiselect(
        "What baby product guidance do you need most? (Select all that apply)",
        ["Car seat recommendations (non-toxic options)",
         "Stroller selection",
         "Crib/bassinet safety",
         "Organic/non-toxic baby products",
         "Baby registry building",
         "Budget-friendly options",
         "Holistic baby care products",
         "Nursery setup"]
    )
    
    st.session_state.responses['feeding_plans'] = st.multiselect(
        "What feeding support interests you? (Select all that apply)",
        ["Breastfeeding education and support",
         "Pumping guidance",
         "Organic formula recommendations",
         "Combination feeding",
         "Finding Black lactation consultants",
         "Dealing with low milk supply",
         "Returning to work while breastfeeding"]
    )
    
    st.session_state.responses['holistic_practices'] = st.multiselect(
        "What holistic baby practices do you want to learn about? (Select all that apply)",
        ["Natural/organic baby products",
         "Cloth diapering",
         "Baby-led weaning",
         "Babywearing",
         "Gentle sleep approaches",
         "Natural remedies for common baby issues",
         "Reducing toxin exposure"]
    )

def community_support_page():
    st.title("Community & Support Needs")
    st.progress(6/8)
    
    st.session_state.responses['support_needs'] = st.multiselect(
        "What type of community support would be valuable? (Select all that apply)",
        ["Connect with other Black mothers in my area",
         "Online support groups",
         "Expert Q&A sessions",
         "Mentor/buddy system",
         "Mental health support",
         "Postpartum support",
         "Partner/family education resources",
         "Single mother support"]
    )
    
    st.session_state.responses['expert_access'] = st.multiselect(
        "What experts would you want access to? (Select all that apply)",
        ["Black OB/GYNs",
         "Black midwives",
         "Black doulas",
         "Lactation consultants",
         "Mental health therapists",
         "Nutritionists/dietitians",
         "Fitness trainers",
         "Pediatricians"]
    )
    
    st.session_state.responses['biggest_challenge'] = st.text_area(
        "What's your biggest challenge or concern right now?",
        value=st.session_state.responses.get('biggest_challenge', ''),
        height=100
    )

def features_preferences_page():
    st.title("App Features & Preferences")
    st.progress(7/8)
    
    st.session_state.responses['must_have_features'] = st.multiselect(
        "What features are MUST-HAVES for you? (Select top 3-5)",
        ["Pregnancy/baby tracking",
         "Meal plans and recipes",
         "Exercise videos",
         "Birth education content",
         "Product recommendations and reviews",
         "Expert consultations",
         "Community forums",
         "Appointment/medication reminders",
         "Baby registry builder",
         "Symptom tracker",
         "Contraction timer",
         "Baby feeding/diaper tracker"]
    )
    
    st.session_state.responses['payment_preference'] = st.radio(
        "What pricing model would you prefer?",
        ["Free with ads",
         "Free basic version with paid premium features",
         "Monthly subscription ($5-10/month)",
         "Monthly subscription ($10-20/month)",
         "One-time purchase",
         "Covered by insurance/Medicaid"]
    )
    
    st.session_state.responses['willing_to_pay'] = st.slider(
        "Maximum you'd pay monthly for a comprehensive app?",
        0, 30, 10, step=5,
        help="$0 to $30/month"
    )
    
    st.session_state.responses['additional_features'] = st.text_area(
        "What features or content are we missing? What would make this app perfect for YOU?",
        value=st.session_state.responses.get('additional_features', ''),
        height=100
    )

def contact_page():
    st.title("Stay Connected")
    st.progress(8/8)
    
    st.markdown("""
    ### Almost done! 
    
    We want to keep you updated on our progress and let you know when the app launches.
    """)
    
    st.session_state.responses['email'] = st.text_input(
        "Email address (required for notifications):",
        value=st.session_state.responses.get('email', '')
    )
    
    st.session_state.responses['notification_preferences'] = st.multiselect(
        "What would you like to hear about? (Select all that apply)",
        ["App launch announcement",
         "Beta testing opportunities",
         "Feature updates",
         "Helpful pregnancy tips and resources",
         "Community events"]
    )
    
    st.session_state.responses['willing_to_beta_test'] = st.radio(
        "Would you be interested in beta testing the app before launch?",
        ["Yes, definitely!", "Maybe", "No"]
    )
    
    st.session_state.responses['feedback'] = st.text_area(
        "Any final thoughts, suggestions, or words of encouragement for us?",
        value=st.session_state.responses.get('feedback', ''),
        height=100
    )

def completion_page():
    st.title("✨ Thank You, Sister! ✨")
    
    st.balloons()
    
    # Generate AI summary
    with st.spinner("Generating your personalized summary..."):
        summary = generate_ai_summary(st.session_state.responses)
    
    st.markdown("### Your Personalized Summary")
    st.info(summary)
    
    st.markdown("""
    ---
    ### What Happens Next?
    
    🙏🏾 **Thank you** for taking the time to share your needs with us!
    
    📊 **Your input matters:** We'll use your responses (and those from other amazing Black mothers) 
    to build an app that truly serves our community.
    
    📧 **We'll be in touch:** Watch your inbox! We'll email you at the address you provided when:
    - We're ready for beta testing
    - The app launches
    - We have helpful resources to share
    
    💪🏾 **Together we're stronger:** You're helping us create something that can support 
    thousands of Black mothers on their pregnancy journeys.
    
    ---
    
    ### Your Assessment Code
    """)
    
    st.code(st.session_state.user_code, language=None)
    
    st.markdown("""
    Keep this code if you want to review your responses later!
    
    **Questions or want to share more?** Feel free to reach out to us anytime.
    
    With love and solidarity,  
    **The Black Mothers App Team** 🤎
    """)
    
    if st.button("🏠 Return to Start"):
        # Clear session state
        st.session_state.page = 0
        st.session_state.responses = {}
        st.session_state.user_code = None
        st.rerun()

# Main app logic
def main():
    st.set_page_config(
        page_title="Black Mothers Assessment",
        page_icon="🤰🏾",
        layout="wide"
    )
    
    # Custom CSS
    st.markdown("""
    <style>
    .stProgress > div > div > div > div {
        background-color: #9D4EDD;
    }
    </style>
    """, unsafe_allow_html=True)
    
    pages = [
        welcome_page,
        demographics_page,
        current_resources_page,
        nutrition_wellness_page,
        birth_preparation_page,
        baby_preparation_page,
        community_support_page,
        features_preferences_page,
        contact_page,
        completion_page
    ]
    
    # Display current page
    if st.session_state.page < len(pages):
        pages[st.session_state.page]()
    
    # Navigation buttons (except for welcome and completion pages)
    if 0 < st.session_state.page < len(pages) - 1:
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            if st.button("⬅️ Previous"):
                st.session_state.page -= 1
                st.rerun()
        
        with col2:
            if st.button("💾 Save Progress"):
                if not st.session_state.user_code and st.session_state.responses.get('email'):
                    st.session_state.user_code = generate_user_code(st.session_state.responses['email'])
                
                if st.session_state.user_code:
                    save_progress()
                    st.success(f"✅ Progress saved! Your code: {st.session_state.user_code}")
                else:
                    st.warning("Please provide your email on the last page to save progress.")
        
        with col3:
            # Validation for required fields on contact page
            if st.session_state.page == 8:  # Contact page
                if st.button("✅ Submit Assessment"):
                    if st.session_state.responses.get('email'):
                        if not st.session_state.user_code:
                            st.session_state.user_code = generate_user_code(st.session_state.responses['email'])
                        save_to_csv()
                        st.session_state.page += 1
                        st.rerun()
                    else:
                        st.error("Please provide your email address to submit.")
            else:
                if st.button("Next ➡️"):
                    st.session_state.page += 1
                    st.rerun()

if __name__ == "__main__":
    main()
