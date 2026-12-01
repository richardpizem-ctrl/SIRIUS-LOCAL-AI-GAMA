import copy,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
GAMA=ROOT
sys.path.insert(0,str(ROOT))
import sirius_knowledge_exchange as exchange

import io,types
from gama_android_documents import AndroidDocumentPicker,read_bounded

class Bindings:
    def bind(self,**kw):self.callback=kw['on_activity_result'];self.bound=True
    def unbind(self,**kw):self.bound=False

class Intent:
    ACTION_OPEN_DOCUMENT='android.intent.action.OPEN_DOCUMENT'
    CATEGORY_OPENABLE='android.intent.category.OPENABLE'
    EXTRA_LOCAL_ONLY='android.intent.extra.LOCAL_ONLY'
    FLAG_GRANT_READ_URI_PERMISSION=1
    def __init__(self,action):self.action=action;self.extras={};self.flags=[];self.categories=[]
    def addCategory(self,c):self.categories.append(c)
    def setType(self,t):self.mime=t
    def putExtra(self,k,v):self.extras[k]=v
    def addFlags(self,f):self.flags.append(f)

class Uri:
    def __init__(self,text='content://local/test'):self.text=text
    def toString(self):return self.text
    @staticmethod
    def parse(text):return text

class PickerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT);self.path=Path(self.temp.name)/'data.json';self.path.write_bytes(b'{"data":"valid bytes"}')
        self.queue=[];self.selected=[];self.errors=[];self.bindings=Bindings();self.descriptors=[];self.launches=[]
        owner=self
        class Descriptor:
            def __init__(self):self.fd=os.open(owner.path,os.O_RDONLY);self.closed=False;owner.descriptors.append(self)
            def getFd(self):return self.fd
            def close(self):os.close(self.fd);self.closed=True
        class Resolver:
            def openFileDescriptor(self,uri,mode):owner.assertEqual(mode,'r');return Descriptor()
        class Activity:
            def startActivityForResult(self,intent,code):owner.launches.append((intent,code))
            def getContentResolver(self):return Resolver()
        self.activity=Activity()
        classes={'android.content.Intent':Intent,'android.net.Uri':Uri,'org.kivy.android.PythonActivity':types.SimpleNamespace(mActivity=self.activity)}
        self.picker=AndroidDocumentPicker(self.queue.append,lambda raw,name:self.selected.append((raw,name)),self.errors.append,
            bindings=self.bindings,autoclass=classes.__getitem__,run_ui=lambda f:f(),start_worker=lambda f:f())
    def tearDown(self):self.picker.close();self.temp.cleanup()
    def flush(self):
        while self.queue:self.queue.pop(0)()
    def result(self,code=-1,uri=None):
        intent=types.SimpleNamespace(getData=lambda:uri or Uri())
        self.picker._on_result(self.picker.request_code,code,intent)

    def test_intent_local_single_read_and_bounded_fd(self):
        self.picker.open();intent,code=self.launches[0]
        self.assertEqual(intent.action,Intent.ACTION_OPEN_DOCUMENT);self.assertIn(Intent.CATEGORY_OPENABLE,intent.categories)
        self.assertTrue(intent.extras[Intent.EXTRA_LOCAL_ONLY]);self.assertEqual(intent.flags,[1])
        self.result();self.flush();self.assertEqual(self.selected[0][0],self.path.read_bytes())
        self.assertTrue(all(d.closed for d in self.descriptors));self.assertFalse(self.picker.busy)

    def test_cancel_and_wrong_request_are_safe(self):
        self.picker.open();self.picker._on_result(-8,-1,None);self.assertFalse(self.queue)
        self.result(0);self.flush();self.assertEqual(self.selected,[(None,'')]);self.assertFalse(self.descriptors)

    def test_duplicate_native_result_processed_once(self):
        self.picker.open();self.result();self.result();self.flush()
        self.assertEqual(len(self.selected),1);self.assertEqual(len(self.descriptors),1)

    def test_reject_non_content_uris(self):
        self.picker.open();self.result(uri=Uri('https://example.invalid/data.json'));self.flush()
        self.assertEqual(self.errors,['invalid_document_uri']);self.assertFalse(self.descriptors)

    def test_closed_picker_ignores_queued_result(self):
        self.picker.open();self.result();self.picker.close();self.flush()
        self.assertFalse(self.selected);self.assertFalse(self.bindings.bound)

    def test_new_request_ignores_old_android_result(self):
        self.picker.open();old=self.picker.request_code;self.result(0);self.flush();self.picker.open()
        self.assertNotEqual(old,self.picker.request_code);self.picker._on_result(old,-1,types.SimpleNamespace(getData=Uri))
        self.assertTrue(self.picker.busy);self.assertEqual(len(self.selected),1)

    def test_read_error_and_launch_error_reported(self):
        self.picker.open();self.path.unlink();self.result();self.flush()
        self.assertEqual(self.errors,['document_read_failed']);self.assertFalse(self.picker.busy)
        self.picker.autoclass=lambda name:(_ for _ in ()).throw(RuntimeError('unavailable'))
        self.picker.open();self.flush();self.assertEqual(self.errors[-1],'picker_launch_failed')

    def test_oversize_document_and_reader(self):
        with self.assertRaises(exchange.ExchangeError):read_bounded(io.BytesIO(b'12345'),limit=4)
        with self.assertRaises(exchange.ExchangeError):read_bounded(io.StringIO('text'))
        with patch('gama_android_documents.MAX_BYTES',4):
            # Default arguments are fixed when defined; patch the worker reader explicitly.
            with patch('gama_android_documents.read_bounded',side_effect=exchange.ExchangeError('size_limit')):
                self.picker.open();self.result();self.flush()
        self.assertEqual(self.errors,['size_limit']);self.assertTrue(all(d.closed for d in self.descriptors))
