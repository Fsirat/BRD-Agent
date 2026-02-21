"""
AI Classifier Module

Uses OpenAI GPT-4o-mini for email classification and draft generation.
Implements exponential backoff for API errors.
"""

import os
import time
from typing import Optional, Tuple
from openai import OpenAI


class AIClassifier:
    """OpenAI-powered email classifier and draft generator."""
    
    def __init__(self, api_key: str):
        """Initialize with OpenAI API key."""
        self.client = OpenAI(api_key=api_key)
        self.model = "gpt-4o-mini"
        self.max_retries = 3
    
    def classify_email(
        self,
        subject: str,
        sender: str,
        body: str,
        category_definitions: dict,
        max_body_length: int = 1000
    ) -> str:
        """
        Classify email into a category using AI.
        
        Args:
            subject: Email subject
            sender: Sender email
            body: Email body (will be trimmed)
            category_definitions: Dict of category definitions
            max_body_length: Max characters of body to use
            
        Returns:
            Category name (defaults to 'Misc' on failure)
        """
        # Trim body to save tokens
        trimmed_body = body[:max_body_length] if len(body) > max_body_length else body
        
        # Build category list
        categories = list(category_definitions.keys())
        category_desc = "\n".join([
            f"- {cat}: {category_definitions[cat][:100]}"
            for cat in categories
        ])
        
        # Build prompt
        prompt = f"""Classify this email into ONE of the following categories. Respond with ONLY the category name, nothing else.

Categories:
{category_desc}

Email to classify:
From: {sender}
Subject: {subject}
Body: {trimmed_body}

Category:"""
        
        # Try classification with retries
        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are an email classifier. Respond with only the category name."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    max_tokens=50
                )
                
                category = response.choices[0].message.content.strip()
                
                # Match category (case-insensitive, partial matching)
                for valid_category in categories:
                    if valid_category.lower() in category.lower():
                        print(f"AI classified as: {valid_category}")
                        return valid_category
                
                # If no match, try exact match
                if category in categories:
                    return category
                
                print(f"AI returned unrecognized category: {category}, defaulting to Misc")
                return 'Misc'
                
            except Exception as e:
                print(f"Classification attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    # Exponential backoff: 1s, 2s, 4s
                    wait_time = 2 ** attempt
                    print(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    print("All classification attempts failed, defaulting to Misc")
                    return 'Misc'
        
        return 'Misc'
    
    def generate_draft_reply(
        self,
        subject: str,
        sender: str,
        body: str,
        max_body_length: int = 1500
    ) -> Optional[str]:
        """
        Generate a friendly draft reply using AI.
        
        Args:
            subject: Email subject
            sender: Sender email
            body: Email body (will be trimmed)
            max_body_length: Max characters of body to use
            
        Returns:
            Draft reply text or None on failure
        """
        # Trim body to save tokens
        trimmed_body = body[:max_body_length] if len(body) > max_body_length else body
        
        # Build prompt
        prompt = f"""Write a friendly, professional reply to this email. Be natural and conversational.

Original Email:
From: {sender}
Subject: {subject}
Body: {trimmed_body}

Your reply:"""
        
        # Try generation with retries
        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a helpful email assistant. Write natural, friendly replies."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    max_tokens=300
                )
                
                reply = response.choices[0].message.content.strip()
                print(f"Generated draft reply ({len(reply)} chars)")
                return reply
                
            except Exception as e:
                print(f"Draft generation attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    # Exponential backoff
                    wait_time = 2 ** attempt
                    print(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    print("All draft generation attempts failed")
                    return None
        
        return None


if __name__ == "__main__":
    # Test script
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv('CHATGPT_API_KEY')
    
    if not api_key:
        print("Error: CHATGPT_API_KEY not found in .env file")
    else:
        classifier = AIClassifier(api_key)
        
        # Test classification
        print("=== Testing Email Classification ===\n")
        
        test_categories = {
            'Personal': 'Personal emails from friends and family',
            'Social': 'Social media notifications and updates',
            'Promotional': 'Marketing emails and promotions',
            'Accounting': 'Invoices, receipts, and financial documents',
            'Sales': 'Sales inquiries and business opportunities',
            'Recruitment': 'Job offers and recruitment emails',
            'Misc': 'Everything else'
        }
        
        test_email = {
            'subject': 'Invoice #12345 for January Services',
            'sender': 'billing@company.com',
            'body': 'Please find attached the invoice for services rendered in January. Total amount due: $500.'
        }
        
        category = classifier.classify_email(
            test_email['subject'],
            test_email['sender'],
            test_email['body'],
            test_categories
        )
        
        print(f"\nResult: {category}")
        
        # Test draft generation
        print("\n=== Testing Draft Reply Generation ===\n")
        
        draft = classifier.generate_draft_reply(
            'Lunch next week?',
            'friend@example.com',
            'Hey! Want to grab lunch next Tuesday? Let me know if you\'re free.'
        )
        
        if draft:
            print(f"\nGenerated draft:\n{draft}")
