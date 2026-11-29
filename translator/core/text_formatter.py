"""Text formatter and quotation synchronizer.
Ensures translated dialogue preserves original dramatic pauses, bracket matching,
and newline endings, preventing JSON parsing errors and game display anomalies.
"""

import re

class TextFormatter:
    @staticmethod
    def align_and_format(orig: str, trans: str) -> str:
        """Aligns brackets, quotation marks, and line breaks between original and translation."""
        if not trans:
            return orig

        # 1. Normalize inner double quotes to Chinese corner brackets to prevent JSON breaks
        # (Only if quotes appear inside the text)
        cleaned = trans

        # 2. Leading Quotes and Brackets
        if orig.startswith('*「') and not cleaned.startswith('*「'):
            cleaned = '*「' + re.sub(r'^[\*“"「\s]+', '', cleaned)
        elif orig.startswith('「') and not cleaned.startswith('「'):
            cleaned = '「' + re.sub(r'^[“"「\s]+', '', cleaned)
        elif orig.startswith('『') and not cleaned.startswith('『'):
            cleaned = '『' + re.sub(r'^[“"『\s]+', '', cleaned)
        elif orig.startswith('（') and not cleaned.startswith('（'):
            cleaned = '（' + re.sub(r'^[（\(\s]+', '', cleaned)
        elif orig.startswith('(') and not (cleaned.startswith('(') or cleaned.startswith('（')):
            cleaned = '(' + cleaned.lstrip(' (（')
        elif orig.startswith('"') and not (cleaned.startswith('"') or cleaned.startswith('“') or cleaned.startswith('「')):
            cleaned = '"' + cleaned.lstrip('“"「 \t')
        elif orig.startswith('“') and not (cleaned.startswith('“') or cleaned.startswith('「')):
            cleaned = '“' + cleaned.lstrip('“"「 \t')
        elif orig.startswith('〉') and not cleaned.startswith('〉'):
            cleaned = '〉' + cleaned.lstrip('〉> \t')

        # 3. Trailing Quotes and Brackets
        if orig.endswith('」') and not cleaned.endswith('」'):
            cleaned = re.sub(r'[”"」\s]+$', '', cleaned) + '」'
        elif orig.endswith('』') and not cleaned.endswith('』'):
            cleaned = re.sub(r'[”"』\s]+$', '', cleaned) + '』'
        elif orig.endswith('）') and not cleaned.endswith('）'):
            cleaned = re.sub(r'[）\)\s]+$', '', cleaned) + '）'
        elif orig.endswith(')') and not (cleaned.endswith(')') or cleaned.endswith('）')):
            cleaned = cleaned.rstrip(' )）') + ')'
        elif (orig.endswith('"') or orig.endswith('”')) and not (cleaned.endswith('"') or cleaned.endswith('”') or cleaned.endswith('」')):
            cleaned = cleaned.rstrip('”"」 \t') + '"'

        # 4. Trailing Atmosphere Symbols (Hearts, notes, waves)
        for sym in ('♥', '♡', '♪', '~', '～', '！', '!', '？', '?'):
            if orig.endswith(sym) and not cleaned.endswith(sym):
                cleaned = cleaned.rstrip() + sym

        # 5. Trailing Newlines synchronization
        if orig.endswith('\r\n') and not cleaned.endswith('\r\n'):
            cleaned = cleaned.rstrip('\r\n') + '\r\n'
        elif orig.endswith('\n') and not cleaned.endswith('\n'):
            cleaned = cleaned.rstrip('\n') + '\n'

        return cleaned
