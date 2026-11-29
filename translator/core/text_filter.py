"""Engine identifier and non-translatable text filter.
Protects game engine internals, WebGL shaders, Pixi.js libraries, script calls,
file extensions, and MTool control codes from corruption.
"""

import re
from typing import Tuple

class EngineFilter:
    PIXI_SHADER_KEYWORDS = (
        'void main', 'vec2', 'vec3', 'vec4', 'gl_', 'gl.', 'uSampler', 'vColor', 'vTexture',
        'precision mediump', 'varying ', 'checkMaxIfStatementsInShader', 'texture cache',
        'PIXI.', 'Pixi.js', 'pixi-gl-core', 'www.pixijs.com', 'attribute ', 'uniform ',
        'RenderTexture', 'BaseTexture', 'GLTexture', 'GLShader', 'TextureManager',
        'TextureGarbageCollector', 'TextureTransform', 'ParticleShader', 'ShaderTilemap',
        'squareShader', 'PrimitiveShader', 'Deprecation Warning', 'Deprecation warning',
        'Failed to load', 'The frameId', 'BaseTextureCache', 'TextureCache', 'TARGET_FPMS',
        'FILTER_RESOLUTION', 'MIPMAP_TEXTURES', 'SPRITE_BATCH_SIZE', 'RETINA_PREFIX',
        'DEFAULT_RENDER_OPTIONS', 'CanvasPrepare', 'WebGLPrepare', 'FXAA_SPAN_MAX',
        'uClampOffset', 'filterMatrix', 'filterArea', 'uClampFrame', 'uSamplerSize',
        'Cannot find module', 'Resource named', 'already exists.'
    )

    SCRIPT_KEYWORDS = (
        '$game', '$data', 'gameScreen.', 'this.changeHp', 'this.gl', 'this.data',
        'GraphicsRenderer', 'GraphicsData', 'AudioManager.', 'SceneManager.'
    )

    FILE_EXT_REGEX = re.compile(
        r'\.(rpgmvp|rpgmvo|png|ogg|m4a|mp3|wav|json|js|css|html|dll|exe|ttf|otf|woff|woff2|rpgsave|csv|dat|txt)$',
        re.I
    )

    SYMBOL_REGEX = re.compile(
        r'^[\d\s\.,_!\?~\*\-\+\=/\\:;\"\'`\<\>\(\)\[\]\{\}\%\$\@\#\&\|\^\~♪—―★☆\u25a0-\u25ff\u2600-\u26ff\u2660-\u266f]+$'
    )

    EVENT_REGEX = re.compile(r'^(EV|SE|BGM|BGS|ME)\d+$', re.I)

    REGEX_PATTERN = re.compile(r'^\^?\([a-zA-Z0-9_|]+\)\$?$')

    @classmethod
    def is_protected(cls, text: str) -> Tuple[bool, str]:
        """Determines whether a string is engine code, system data, or non-translatable.
        Returns:
            (is_protected, reason)
        """
        if not text or not text.strip():
            return True, "empty"

        s = text.strip()

        # Pure numbers
        if s.isdigit():
            return True, "digit"

        # Timestamp or IDs
        if re.fullmatch(r'179\d{10}', s):
            return True, "timestamp"

        # Event IDs
        if cls.EVENT_REGEX.match(s):
            return True, "event_id"

        # Pure symbols and punctuations
        if cls.SYMBOL_REGEX.match(s):
            return True, "symbol"

        # File paths and extensions
        if cls.FILE_EXT_REGEX.search(s):
            return True, "file_path"

        # Regex patterns dumped by plugins
        if cls.REGEX_PATTERN.match(s):
            return True, "regex_pattern"

        # Pixi.js & WebGL shaders (critical: translating these crashes RPG Maker MV/MZ)
        if any(kw in text for kw in cls.PIXI_SHADER_KEYWORDS):
            return True, "pixi_shader"

        # CSS / Font definitions
        if any(kw in text for kw in ['@font-face', 'font-family:', 'src: url(', '10px']):
            return True, "font_css"

        # JavaScript code & engine variables
        if any(kw in text for kw in cls.SCRIPT_KEYWORDS):
            return True, "js_code"

        # Common plugin script tags
        if s in ('-1', ', text:', 'function', '{', '}', 'return {', '); }', 'src: url('):
            return True, "tech_string"

        if s in ('YEP_EventChasePlayer', 'YEP_RegionRestrictions', 'Plugin Commands', 'AnotherNewGame'):
            return True, "plugin_name"

        return False, "translatable"
