import ast
import importlib
import os
from pathlib import Path
import tempfile
import unittest

ROOT=Path(os.environ.get('SIRIUS_ANDROID_TEST_ROOT',str(Path(__file__).resolve().parent))).resolve()
SOURCE=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(SOURCE))


class InitializerTests(unittest.TestCase):
    def test_no_misspelled_initializers_or_whitespace_names(self):
        bad=[]
        for p in SOURCE.rglob('*'):
            if not p.is_file():continue
            if p.name!=p.name.strip() or p.name.lstrip().startswith('__init__') and p.name!='__init__.py':bad.append(str(p.relative_to(SOURCE)))
        self.assertEqual(bad,[])

    def test_all_relative_initializer_modules_exist(self):
        missing=[]
        for p in SOURCE.rglob('__init__.py'):
            for node in ast.walk(ast.parse(p.read_text(encoding='utf-8-sig'))):
                if isinstance(node,ast.ImportFrom) and node.level and node.module:
                    parent=p.parent
                    for _ in range(node.level-1):parent=parent.parent
                    target=parent.joinpath(*node.module.split('.'))
                    if not target.with_suffix('.py').exists() and not (target/'__init__.py').exists():missing.append((str(p.relative_to(SOURCE)),node.module))
        self.assertEqual(missing,[])

    def test_vision_exports_existing_implementations(self):
        module=importlib.import_module('runtime_mobile.vision_deterministic_flow_v3')
        expected={'VisionFlowDetect','VisionFlowFallback','VisionFlowHomework','VisionFlowOCR','VisionFlowScene'}
        self.assertEqual(set(module.__all__),expected)
        self.assertTrue(all(callable(getattr(module,name)) for name in expected))
        self.assertFalse(any(hasattr(module,name) for name in ('VisionRouter','VisionSanitizer','VisionFlow')))

    def test_vision_scene_still_runs_supplied_steps(self):
        module=importlib.import_module('runtime_mobile.vision_deterministic_flow_v3')
        def step(context):context['value']+=1;return context
        result=module.VisionFlowScene('test',[step]).run({'value':1})
        self.assertEqual(result['status'],'ok');self.assertEqual(result['context']['value'],2)

    def test_sandbox_exports_and_existing_deny_rules(self):
        module=importlib.import_module('runtime_mobile.sandbox_enforcement_v3')
        self.assertTrue(all(hasattr(module,name) for name in module.__all__))
        old=Path.cwd()
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            try:
                os.chdir(td);sandbox=module.SandboxCore()
                self.assertTrue(sandbox.check_permission('vision_engine','read_image'))
                self.assertFalse(sandbox.check_permission('vision_engine','write_file'))
                self.assertFalse(sandbox.check_permission('unknown','anything'))
                with self.assertRaises(PermissionError):sandbox.enforce('unknown','anything')
            finally:os.chdir(old)

    def test_schoolwork_normalizer_export_and_compatibility_alias(self):
        module=importlib.import_module('runtime_mobile.schoolwork_reasoning_v3')
        self.assertTrue(all(hasattr(module,name) for name in module.__all__))
        self.assertIs(module.ProblemNormalizer,module.ReasoningNormalizer)
        self.assertEqual(module.ReasoningNormalizer().normalize('  a  + b  '),'a + b')
