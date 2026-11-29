import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prompts import build_system_prompt
from core.text_filter import EngineFilter
from core.text_formatter import TextFormatter
from core.glossary_manager import GlossaryManager
from core.api_client import APIClient

# Test 1: Engine filter
assert EngineFilter.is_protected('void main(void) { gl_FragColor = vColor; }')[0] is True
assert EngineFilter.is_protected('EV005')[0] is True
assert EngineFilter.is_protected('image.rpgmvp')[0] is True
assert EngineFilter.is_protected('Hello world')[0] is False

# Test 2: Text Formatter
assert TextFormatter.align_and_format('「Hello」', '你好') == '「你好」'
assert TextFormatter.align_and_format('*「Ah...」', '啊……') == '*「啊……」'
assert TextFormatter.align_and_format('Good morning\r\n', '早上好') == '早上好\r\n'

# Test 3: API Client JSON parser with broken quotes
broken_json = '{\n"0": "She said \\"stop\\" to him",\n"1": "Yes"\n}'
parsed = APIClient.parse_json_safely(broken_json)
assert parsed.get('0') is not None
assert parsed.get('1') == 'Yes'

# Test 4: Glossary
dicts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dicts')
gm = GlossaryManager(
    common_menu_file=os.path.join(dicts_dir, 'common_menu_terms.json'),
    neutralize_file=os.path.join(dicts_dir, 'neutralize_words.json')
)
assert gm.menu_terms.get('Yes') == '是'
assert gm.is_neutralized('of') is True

# Test 5: System prompt
prompt = build_system_prompt(game_title='Test Game')
assert '八大核心准则' in prompt
assert 'Test Game' in prompt

print('All unit tests passed successfully!')
