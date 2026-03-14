
import json
import re

def mock_parse_logic(content, category):
    # This is a copy of the logic implemented in views.py for verification
    try:
        match = re.search(r'(\{.*\})', content, re.DOTALL)
        if match:
            json_str = match.group(1)
        else:
            json_str = content

        prediction = json.loads(json_str)
        
        prediction.setdefault('actual_market_price', 0)
        prediction.setdefault('suggested_starting_price', prediction.get('suggested_price_inr', 0))
        prediction.setdefault('predicted_highest_bid', 0)
        prediction.setdefault('suggested_deadline_days', 7)
        return prediction
        
    except json.JSONDecodeError:
        # Fallback logic
        suggested_price = 1000 # dummy
        market_price = int(suggested_price * 1.2)
        highest_bid = int(suggested_price * 1.5)
        
        category_lower = category.lower() if category else ''
        if any(k in category_lower for k in ['antique', 'art', 'jewel', 'luxury']):
            fallback_deadline = 14
        elif any(k in category_lower for k in ['electronic', 'vehicle', 'property']):
            fallback_deadline = 7
        else:
            fallback_deadline = 7
            
        return {
            'actual_market_price': market_price,
            'suggested_starting_price': suggested_price,
            'predicted_highest_bid': highest_bid,
            'suggested_deadline_days': fallback_deadline,
        }

# Test cases
test_category = "Antiques"
test_json = '{"actual_market_price": 5000, "suggested_starting_price": 4000, "predicted_highest_bid": 6000, "suggested_deadline_days": 10}'
test_malformed = 'The price should be 5000 and it takes 14 days.'

print("JSON Parse result:", mock_parse_logic(test_json, test_category))
print("Malformed Parse result (Antique):", mock_parse_logic(test_malformed, test_category))
print("Malformed Parse result (Unknown):", mock_parse_logic(test_malformed, "Generic"))
