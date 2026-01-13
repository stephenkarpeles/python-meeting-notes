from http.server import BaseHTTPRequestHandler
import json
import re


def extract_key_phrase(sentence):
    """Extract the main subject/verb phrase from a sentence"""
    sentence = re.sub(r'^(?:we|i|they|the team|everyone)\s+(?:talked|discussed|said|mentioned|noted)\s+about\s+', '', sentence.lower())
    sentence = re.sub(r'^(?:so|well|okay|anyway),?\s*', '', sentence)
    parts = re.split(r'[,.]', sentence)
    if parts:
        key_part = parts[0].strip()
        # Remove trailing "and stuff" type phrases
        key_part = re.sub(r'\s+(?:and|or)\s+(?:stuff|things|etc)\.?$', '', key_part)
        return key_part.capitalize()
    return sentence.capitalize()


def generate_title(lines, key_points, action_items):
    """Generate a concise title from the content"""
    title_keywords = {
        'planning': ['plan', 'planning', 'agenda', 'schedule'],
        'review': ['review', 'discuss', 'go over', 'recap'],
        'action items': ['action', 'todo', 'tasks', 'follow up'],
        'food': ['food', 'dish', 'potluck', 'catering', 'meal', 'taco', 'dinner', 'lunch'],
        'maintenance': ['fix', 'repair', 'maintenance', 'sink', 'drain', 'broken'],
        'budget': ['budget', 'cost', 'expense', 'price', 'financial'],
        'team': ['team', 'everyone', 'volunteer', 'staff', 'members'],
    }
    
    text_content = ' '.join(lines).lower()
    topic_scores = {}
    for topic, keywords in title_keywords.items():
        score = sum(1 for keyword in keywords if keyword in text_content)
        if score > 0:
            topic_scores[topic] = score
    
    if topic_scores:
        top_topic = max(topic_scores.items(), key=lambda x: x[1])[0]
        if top_topic == 'food':
            return "Food Planning & Coordination"
        elif top_topic == 'maintenance':
            return "Maintenance Tasks"
        elif top_topic == 'budget':
            return "Budget Review"
        elif top_topic == 'team':
            return "Team Coordination"
        elif top_topic == 'action items':
            return "Action Items & Follow-ups"
        elif top_topic == 'review':
            return "Meeting Review"
        elif top_topic == 'planning':
            return "Planning Session"
    
    if lines:
        first_line = re.sub(r'^[-*\d+\.]\s*', '', lines[0]).strip()
        # Try to get the main topic
        first_sentence = first_line.split('.')[0].strip()
        if len(first_sentence) < 50:
            return first_sentence
        else:
            words = first_sentence.split()[:6]
            return ' '.join(words) + '...'
    
    return "Meeting Notes"


def is_action_item(text):
    """Determine if text represents an action item using patterns"""
    text_lower = text.lower()
    
    imperative_patterns = [
        r'^(?:need|must|should|will|have to|going to|gonna|fix|clean|update|create|implement|review|schedule|send|meet|do|complete|finish)',
        r'^(?:we|i|they)\s+(?:need|must|should|will|have to|going to|gonna)',
        r'^(?:we\'re|we are|i\'m|i am)\s+going to',
    ]
    
    for pattern in imperative_patterns:
        if re.search(pattern, text_lower):
            return True
    
    action_modal_patterns = [
        r'\b(?:need to|must|should|have to|going to)\s+\w+',
        r'\b(?:todo|action|fix|clean|update|create|implement|review|schedule|send)\b',
    ]
    
    for pattern in action_modal_patterns:
        if re.search(pattern, text_lower):
            return True
    
    future_indicators = [
        r'\b(?:will|going to|gonna)\s+\w+',
        r'\b(?:by\s+\w+day|before|after)\b',  # Time-bound actions
    ]
    
    if any(re.search(pattern, text_lower) for pattern in future_indicators):
        action_verbs = ['fix', 'clean', 'do', 'complete', 'send', 'review', 'update', 'create']
        if any(verb in text_lower for verb in action_verbs):
            return True
    
    task_patterns = [
        r'\b(?:volunteer|assign|task|responsibility)\b',
        r'\[(?:action|todo|do|task)\]',
    ]
    
    for pattern in task_patterns:
        if re.search(pattern, text_lower):
            return True
    
    return False


def summarize_notes(text):
    """
    Processes messy bullet notes and extracts:
    - Title (concise, meaningful)
    - Key points (summarized, not copied)
    - Action items
    - Questions
    """
    if not text or not text.strip():
        return {
            "title": "",
            "key_points": [],
            "action_items": [],
            "questions": [],
            "word_count": 0
        }
    
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    questions = []
    key_points = []
    action_items = []
    
    for line in lines:
        clean_line = re.sub(r'^[-*\d+\.]\s*', '', line).strip()
        if not clean_line:
            continue
        
        if clean_line.rstrip().endswith('?'):
            question = clean_line.rstrip('?').strip()
            questions.append(question + '?')
            continue
        
        if is_action_item(clean_line):
            action_items.append(clean_line)
        else:
            key_phrase = extract_key_phrase(clean_line)
            if key_phrase and len(key_phrase) > 10:
                is_duplicate = any(
                    key_phrase.lower() in existing.lower() or existing.lower() in key_phrase.lower()
                    for existing in key_points
                    if len(existing) > 10
                )
                if not is_duplicate:
                    key_points.append(key_phrase)
    
    title = generate_title(lines, key_points, action_items)
    
    # If no key points but we have content, use first line as fallback
    if not key_points and lines:
        first_line = re.sub(r'^[-*\d+\.]\s*', '', lines[0]).strip()
        first_sentence = first_line.split('.')[0].strip()
        if first_sentence and first_sentence not in key_points:
            key_points.append(first_sentence[:100])  
    
    word_count = len(text.split())
    
    return {
        "title": title,
        "key_points": key_points,
        "action_items": action_items,
        "questions": questions,
        "word_count": word_count
    }


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            text = data.get('text', '')
            result = summarize_notes(text)
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            
            self.wfile.write(json.dumps(result).encode('utf-8'))
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
