
from core.rules import rule_labels
import traceback

try:
    text = "Python deneyimim var. React Native kullandım."
    result = rule_labels(text)
    print("Success!")
    print(result)
except Exception:
    traceback.print_exc()
