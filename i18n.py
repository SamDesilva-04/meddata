"""English / Malayalam / Tamil / Hindi UI strings."""
import streamlit as st

LANGUAGES = {"en": "English", "ml": "മലയാളം", "ta": "தமிழ்", "hi": "हिंदी"}

_T = {
 "signin":      {"en": "Sign in", "ml": "സൈൻ ഇൻ", "ta": "உள்நுழை", "hi": "साइन इन"},
 "signup":      {"en": "Create account", "ml": "അക്കൗണ്ട് ഉണ്ടാക്കുക", "ta": "கணக்கை உருவாக்கு", "hi": "खाता बनाएँ"},
 "signout":     {"en": "Sign out", "ml": "സൈൻ ഔട്ട്", "ta": "வெளியேறு", "hi": "साइन आउट"},
 "email":       {"en": "Email", "ml": "ഇമെയിൽ", "ta": "மின்னஞ்சல்", "hi": "ईमेल"},
 "password":    {"en": "Password", "ml": "പാസ്‌വേഡ്", "ta": "கடவுச்சொல்", "hi": "पासवर्ड"},
 "name":        {"en": "Full name", "ml": "പൂർണ്ണ നാമം", "ta": "முழு பெயர்", "hi": "पूरा नाम"},
 "pid":         {"en": "Patient ID (MRN)", "ml": "രോഗി ഐഡി (MRN)", "ta": "நோயாளி எண் (MRN)", "hi": "रोगी आईडी (MRN)"},
 "role":        {"en": "I am a", "ml": "ഞാൻ ഒരു", "ta": "நான் ஒரு", "hi": "मैं हूँ"},
 "r_patient":   {"en": "Patient", "ml": "രോഗി", "ta": "நோயாளி", "hi": "रोगी"},
 "r_clinician": {"en": "Clinician", "ml": "ഡോക്ടർ", "ta": "மருத்துவர்", "hi": "चिकित्सक"},
 "r_admin":     {"en": "Admin", "ml": "അഡ്മിൻ", "ta": "நிர்வாகி", "hi": "व्यवस्थापक"},
 "r_family":   {"en": "Family", "ml": "കുടുംബം", "ta": "குடும்பம்", "hi": "परिवार"},
 "next_visit":  {"en": "Next Visit", "ml": "അടുത്ത സന്ദർശനം", "ta": "அடுத்த வருகை", "hi": "अगली विज़िट"},
 "healthomograph": {"en": "Longitudinal Health Index", "ml": "ദീർഘകാല ആരോഗ്യ സൂചിക", "ta": "நீண்டகால உடல்நல குறியீடு", "hi": "दीर्घकालीन स्वास्थ्य सूचकांक"},
 "simplified":  {"en": "✦ Simplified", "ml": "✦ ലഘൂകൃതം", "ta": "✦ எளிமை", "hi": "✦ सरल"},
 "advanced":    {"en": "⚡ Advanced", "ml": "⚡ വിശദം", "ta": "⚡ மேம்பட்ட", "hi": "⚡ विस्तृत"},
 "my_health":   {"en": "My health", "ml": "എന്റെ ആരോഗ്യം", "ta": "என் உடல்நலம்", "hi": "मेरा स्वास्थ्य"},
 "new_report":  {"en": "Add a report", "ml": "റിപ്പോർട്ട് ചേർക്കുക", "ta": "அறிக்கை சேர்", "hi": "रिपोर्ट जोड़ें"},
 "notes":       {"en": "Consult notes", "ml": "കൺസൾട്ട് നോട്ടുകൾ", "ta": "ஆலோசனை குறிப்புகள்", "hi": "परामर्श नोट्स"},
 "inbox":       {"en": "Inbox", "ml": "ഇൻബോക്സ്", "ta": "இன்பாக்ஸ்", "hi": "इनबॉक्स"},
 "cohort":      {"en": "Cohort", "ml": "രോഗി ഗ്രൂപ്പ്", "ta": "குழு", "hi": "समूह"},
 "patient360":  {"en": "Patient 360", "ml": "രോഗി 360", "ta": "நோயாளி 360", "hi": "रोगी 360"},
 "decisions":   {"en": "Decision support", "ml": "തീരുമാന സഹായം", "ta": "முடிவு ஆதரவு", "hi": "निर्णय सहायता"},
 "admin":       {"en": "Admin", "ml": "അഡ്മിൻ", "ta": "நிர்வாகம்", "hi": "प्रशासन"},
 "score":       {"en": "Health score", "ml": "ആരോഗ്യ സ്കോർ", "ta": "ஆரோக்கிய மதிப்பெண்", "hi": "स्वास्थ्य स्कोर"},
 "risk":        {"en": "Overall risk", "ml": "മൊത്തം അപകടം", "ta": "மொத்த ஆபத்து", "hi": "कुल जोखिम"},
 "last_visit":  {"en": "Last visit", "ml": "അവസാന സന്ദർശനം", "ta": "கடைசி வருகை", "hi": "अंतिम विज़िट"},
 "in_range":    {"en": "In range", "ml": "പരിധിക്കുള്ളിൽ", "ta": "வரம்பில்", "hi": "सीमा में"},
 "attention":   {"en": "Needs attention", "ml": "ശ്രദ്ധ ആവശ്യം", "ta": "கவனம் தேவை", "hi": "ध्यान दें"},
 "improving":   {"en": "Improving", "ml": "മെച്ചപ്പെടുന്നു", "ta": "மேம்படுகிறது", "hi": "सुधार"},
 "ai_summary":  {"en": "AI summary", "ml": "AI സംഗ്രഹം", "ta": "AI சுருக்கம்", "hi": "AI सारांश"},
 "ask":         {"en": "Ask about your results…", "ml": "നിങ്ങളുടെ ഫലങ്ങളെക്കുറിച്ച് ചോദിക്കൂ…", "ta": "உங்கள் முடிவுகள் பற்றி கேளுங்கள்…", "hi": "अपने परिणामों के बारे में पूछें…"},
 "upload":      {"en": "Upload report (PDF or text)", "ml": "റിപ്പോർട്ട് അപ്‌ലോഡ് ചെയ്യുക", "ta": "அறிக்கையைப் பதிவேற்று", "hi": "रिपोर्ट अपलोड करें"},
 "analyse":     {"en": "Analyse and save", "ml": "വിശകലനം ചെയ്ത് സംരക്ഷിക്കുക", "ta": "பகுப்பாய்வு செய்து சேமி", "hi": "विश्लेषण करें और सहेजें"},
 "save_note":   {"en": "Save note", "ml": "നോട്ട് സംരക്ഷിക്കുക", "ta": "குறிப்பை சேமி", "hi": "नोट सहेजें"},
 "no_data":     {"en": "No results yet. Add a report to see your health story.", "ml": "ഇതുവരെ ഫലങ്ങൾ ഇല്ല. ഒരു റിപ്പോർട്ട് ചേർക്കുക.", "ta": "இன்னும் முடிவுகள் இல்லை.", "hi": "अभी कोई परिणाम नहीं।"},
 "language":    {"en": "Language", "ml": "ഭാഷ", "ta": "மொழி", "hi": "भाषा"},
 "medicines":   {"en": "Medicines", "ml": "മരുന്നുകൾ", "ta": "மருந்துகள்", "hi": "दवाइयाँ"},
 "send_msg":    {"en": "Send message", "ml": "സന്ദേശം അയക്കുക", "ta": "செய்தி அனுப்பு", "hi": "संदेश भेजें"},
}

def lang() -> str:
    return st.session_state.get("lang", "en")

def t(key: str) -> str:
    d = _T.get(key, {})
    return d.get(lang()) or d.get("en") or key

def picker():
    cur = lang()
    sel = st.segmented_control("lang", list(LANGUAGES), default=cur, format_func=LANGUAGES.get,
                               label_visibility="collapsed", key="_lang_pick")
    if sel and sel != cur:
        st.session_state["lang"] = sel
        st.rerun()
