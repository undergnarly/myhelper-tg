"""
AI Parser module for extracting structured data from text
Uses Groq API or simple regex patterns
"""
import re
import json
from typing import Dict, Optional
import os


class AIParser:
    def __init__(self, api_key: Optional[str] = None):
        """Initialize AI parser"""
        self.api_key = api_key
        self.use_groq = api_key is not None

        if self.use_groq:
            try:
                from groq import Groq
                self.client = Groq(api_key=api_key)
            except ImportError:
                print("Groq not available, using regex parser")
                self.use_groq = False

    def parse_finance_text(self, text: str, category: str, subcategory: str = None) -> Dict:
        """
        Parse finance text to extract structured data
        Returns: {description, amount, currency, invoice_number}
        """
        if self.use_groq:
            return self._parse_with_openai(text, category, subcategory)
        else:
            return self._parse_with_regex(text)

    def _parse_with_regex(self, text: str) -> Dict:
        """Parse using regex patterns"""
        result = {
            'description': text,
            'amount': 0.0,
            'currency': None,
            'invoice_number': None
        }

        # Try to extract amount and currency
        # Patterns: "150000 idr", "150,000 IDR", "100 USD", "$100", "100руб"
        patterns = [
            r'(\d+[,.]?\d*)\s*(idr|usd|rub|eur|myr|thb|руб|dollars?|рублей)',
            r'[$€£¥]\s*(\d+[,.]?\d*)',
            r'(\d+[,.]?\d*)',  # Just numbers as fallback
        ]

        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                if len(match.groups()) == 2:
                    amount_str = match.group(1).replace(',', '')
                    currency = match.group(2).upper()

                    # Normalize currency codes
                    currency_map = {
                        'DOLLARS': 'USD',
                        'DOLLAR': 'USD',
                        'РУБ': 'RUB',
                        'РУБЛЕЙ': 'RUB'
                    }
                    currency = currency_map.get(currency, currency)
                else:
                    amount_str = match.group(1).replace(',', '')
                    currency = 'IDR'  # Default currency

                try:
                    result['amount'] = float(amount_str)
                    result['currency'] = currency
                    break
                except ValueError:
                    pass

        # Try to extract invoice number
        invoice_patterns = [
            r'invoice[:\s#]+([A-Z0-9-]+)',
            r'inv[:\s#]+([A-Z0-9-]+)',
            r'#([A-Z0-9-]+)',
        ]

        for pattern in invoice_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result['invoice_number'] = match.group(1)
                break

        # Clean description (remove amount and invoice from it)
        description = text
        if result['amount'] > 0:
            description = re.sub(r'\d+[,.]?\d*\s*(idr|usd|rub|eur|myr|thb|руб|dollars?|рублей)?', '', description, flags=re.IGNORECASE)
        if result['invoice_number']:
            description = re.sub(r'invoice[:\s#]+[A-Z0-9-]+', '', description, flags=re.IGNORECASE)
            description = re.sub(r'inv[:\s#]+[A-Z0-9-]+', '', description, flags=re.IGNORECASE)

        result['description'] = description.strip()

        return result

    def _parse_with_openai(self, text: str, category: str, subcategory: str = None) -> Dict:
        """Parse using Groq API"""
        try:
            system_prompt = """You are a financial data parser. Extract structured information from user's expense text.
Return JSON with fields: description (what was purchased), amount (numeric), currency (ISO code like IDR, USD, etc), invoice_number (if mentioned).
If invoice number is not mentioned, set it to null. Be smart about understanding different formats."""

            user_prompt = f"Category: {category}, Subcategory: {subcategory or 'N/A'}\nText: {text}"

            response = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )

            parsed = json.loads(response.choices[0].message.content)
            return {
                'description': parsed.get('description', text),
                'amount': float(parsed.get('amount', 0)),
                'currency': parsed.get('currency', 'IDR'),
                'invoice_number': parsed.get('invoice_number')
            }
        except Exception as e:
            print(f"Groq parsing error: {e}, falling back to regex")
            return self._parse_with_regex(text)

    def merge_ideas(self, ideas: list) -> str:
        """Merge and organize similar ideas using AI"""
        if not self.use_groq or not ideas:
            return "\n\n".join([f"• {idea}" for idea in ideas])

        try:
            system_prompt = """You are an idea organizer. Group similar ideas together and present them in a structured, readable format.
Combine related concepts but preserve unique details. Return organized markdown text."""

            user_prompt = f"Organize these ideas:\n" + "\n".join([f"- {idea}" for idea in ideas])

            response = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.5
            )

            return response.choices[0].message.content
        except Exception as e:
            print(f"Idea merging error: {e}")
            return "\n\n".join([f"• {idea}" for idea in ideas])
