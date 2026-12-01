from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.utils import platform
from pathlib import Path
from threading import Thread

from runtime_mobile.main import create_runtime
from gama_pack_import import ImportSession, attach_local_store
from gama_android_documents import AndroidDocumentPicker, read_bounded
from sirius_knowledge_exchange import ExchangeError


class GamaApp(App):
    def build(self):
        self.title = "SIRIUS GAMA 0.1.5"
        runtime = create_runtime()
        self.runtime = runtime
        self.local_store = attach_local_store(runtime['context'], Path(self.user_data_dir) / 'knowledge-packs')
        self.import_session = ImportSession(self.local_store, runtime['context'])
        self._picker = None
        self._preview = None
        self._file_popup = None
        self._paused = False
        self._stopped = False
        self._deferred_document = None
        self._selection_cancelled = False
        self.core = runtime["runtime_core"]
        self.router = runtime["nl_router"]
        ready = self.core.initialize()["status"] == "initialized"
        self.ready = ready

        # Leave room below Android system chrome, including while typing.
        top_padding = dp(16)
        if platform == "android":
            top_padding = dp(48)
            Window.softinput_mode = "below_target"
        layout = BoxLayout(
            orientation="vertical",
            padding=[dp(16), top_padding, dp(16), dp(16)],
            spacing=dp(12),
        )
        self.question = TextInput(
            hint_text="Čo vytvára fotosyntéza?",
            multiline=False,
            size_hint_y=None,
            height=dp(52),
            disabled=not ready,
        )
        button = Button(text="Opýtať sa", size_hint_y=None, height=dp(48), disabled=not ready)
        self.answer = Label(
            text="Napíš otázku." if ready else "GAMA sa nepodarilo spustiť.",
            halign="left",
            valign="top",
        )
        # Long imported answers must remain readable on a narrow phone screen.
        self.answer.size_hint_y = None
        self.answer.bind(texture_size=lambda label, size: setattr(label, 'height', max(dp(80), size[1])))
        self.answer.bind(width=lambda label, width: setattr(label, 'text_size', (max(dp(40), width), None)))
        answer_scroll = ScrollView(do_scroll_x=False)
        answer_scroll.add_widget(self.answer)
        self.question.bind(on_text_validate=self.ask)
        button.bind(on_release=self.ask)
        actions = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        clear_button = Button(text="Vymazať")
        example_button = Button(text="Príklad", disabled=not ready)
        clear_button.bind(on_release=self.clear)
        example_button.bind(on_release=self.ask_example)
        actions.add_widget(clear_button)
        actions.add_widget(example_button)
        self.import_button = Button(text='Importovať', disabled=not ready)
        self.import_button.bind(on_release=self.open_importer)
        actions.add_widget(self.import_button)

        for widget in (self.question, button, actions, answer_scroll):
            layout.add_widget(widget)
        return layout

    def clear(self, *_):
        self._selection_cancelled = True
        self._cancel_pending()
        self.question.text = ""
        if not self.question.disabled:
            self.answer.text = "Napíš otázku."

    def ask_example(self, *_):
        self.question.text = "Čo vytvára fotosyntéza?"
        self.ask()

    def ask(self, *_):
        question = self.question.text.strip()
        if not question:
            return
        self._selection_cancelled = True
        self._cancel_pending()

        result = self.core.handle_event(self.router.route(question))
        matches = result.get("results", [])
        if matches:
            self.answer.text = "\n\n".join(
                f'{match["answer"]}\nZdroj: {match["source"]}' for match in matches
            )
        else:
            self.answer.text = result.get("message") or "Skús otázku zo školského balíka."

    def _cancel_pending(self):
        self.import_session.cancel()
        popup = self._preview
        self._preview = None
        if popup is not None:
            popup.dismiss()

    def open_importer(self, *_):
        if not self.ready or self._stopped:
            return
        if self._file_popup is not None or (self._picker is not None and self._picker.busy):
            return
        self._cancel_pending()
        self._selection_cancelled = False
        try:
            self.import_session._allowed()
            self.import_button.disabled = True
            if platform == 'android':
                if self._picker is None:
                    schedule = lambda callback: Clock.schedule_once(lambda dt: callback(), 0)
                    self._picker = AndroidDocumentPicker(schedule, self._on_document, self._import_error)
                self._picker.open()
                self.answer.text = 'Vyber lokálny balík JSON v úložisku telefónu.'
            else:
                self._open_desktop_picker()
        except Exception as exc:
            self._import_error(str(exc) if isinstance(exc, ExchangeError) else 'picker_unavailable')

    def _open_desktop_picker(self):
        from kivy.uix.filechooser import FileChooserListView
        chooser = FileChooserListView(filters=['*.json'], multiselect=False)
        body = BoxLayout(orientation='vertical', spacing=dp(8), padding=dp(8))
        body.add_widget(chooser)
        buttons = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        choose = Button(text='Vybrať')
        cancel = Button(text='Zrušiť')
        buttons.add_widget(choose); buttons.add_widget(cancel); body.add_widget(buttons)
        popup = Popup(title='Vyber lokálny balík', content=body, size_hint=(.94, .88), auto_dismiss=False)
        self._file_popup = popup
        def finish(*_):
            self._file_popup = None
            popup.dismiss()
        def selected(*_):
            if not chooser.selection:
                return
            filename = chooser.selection[0]
            finish()
            def read_file():
                try:
                    with open(filename, 'rb') as stream:
                        raw = read_bounded(stream)
                    Clock.schedule_once(lambda dt: self._on_document(raw, Path(filename).name), 0)
                except Exception:
                    Clock.schedule_once(lambda dt: self._import_error('document_read_failed'), 0)
            Thread(target=read_file, daemon=True).start()
        def cancelled(*_):
            finish(); self._on_document(None, '')
        choose.bind(on_release=selected); cancel.bind(on_release=cancelled)
        popup.open()

    def _on_document(self, raw, name):
        if self._stopped:
            return
        if self._paused:
            self._deferred_document = (raw, name)
            return
        self.import_button.disabled = not self.ready
        if self._selection_cancelled:
            return
        if raw is None:
            self.answer.text = 'Výber balíka bol zrušený.'
            return
        try:
            preview = self.import_session.prepare_bytes(raw, display_name=name)
            message = (f"Balík: {preview['graph_id']}\nJazyk: {preview['language'].upper()}\n"
                f"Počet entít: {preview['entities']}\nPočet vzťahov: {preview['relations']}\n\n"
                'Poznatky zostanú uložené aj po zatvorení GAMY.\n'
                'Vyberaj iba miestny balík, ktorého pôvod poznáš.')
            if preview['previous_checksum'] is not None:
                message += (f"\n\nNahradí sa predchádzajúca snímka.\n"
                    f"Odoberie sa entít: {preview['removed_entities']}; vzťahov: {preview['removed_relations']}.")
            if preview['language'] == 'en':
                message += '\n\nOtázky v tomto paneli zatiaľ používajú slovenský graf.'
            self._show_preview(message, preview['request_id'])
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self._import_error(str(exc))

    def _show_preview(self, message, request_id):
        body = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(10))
        scroll = ScrollView(do_scroll_x=False)
        label = Label(text=message, halign='left', valign='top', size_hint_y=None)
        label.bind(width=lambda item, width: setattr(item, 'text_size', (width, None)))
        label.bind(texture_size=lambda item, size: setattr(item, 'height', size[1]))
        scroll.add_widget(label); body.add_widget(scroll)
        actions = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        yes, no = Button(text='Uložiť'), Button(text='Zrušiť')
        actions.add_widget(yes); actions.add_widget(no); body.add_widget(actions)
        popup = Popup(title='Uložiť balík do GAMY?', content=body, size_hint=(.94, .82), auto_dismiss=False)
        self._preview = popup
        def decide(approved):
            if self._preview is not popup:
                return
            self._preview = None
            try:
                result = self.import_session.approve(request_id, approved)
                self.answer.text = result.get('message') or 'Balík je uložený.'
            except (OSError, ValueError, TypeError, KeyError) as exc:
                self._import_error(str(exc))
            finally:
                popup.dismiss()
        def dismissed(*_):
            if self._preview is popup:
                self._preview = None
                self.import_session.cancel()
        yes.bind(on_release=lambda *_: decide(True))
        no.bind(on_release=lambda *_: decide(False))
        popup.bind(on_dismiss=dismissed)
        popup.open()

    def _import_error(self, reason):
        if self._stopped:
            return
        self.import_button.disabled = not self.ready
        self._cancel_pending()
        messages = {'consent_expired': 'Potvrdenie vypršalo. Vyber balík znova.',
            'permission_denied': 'Aktuálny profil nemá povolený import.',
            'size_limit': 'Vybraný balík je príliš veľký.',
            'graph_identity_conflict': 'Pre tento jazyk je uložený iný graf. Import bol zastavený.',
            'previous_version_conflict': 'Uložené údaje sa zmenili. Vyber balík znova.'}
        self.answer.text = messages.get(reason, 'Balík sa nepodarilo overiť alebo uložiť. Predchádzajúce poznatky zostali zachované.')

    def on_pause(self):
        self._paused = True
        self._cancel_pending()
        return True

    def on_resume(self):
        self._paused = False
        document = self._deferred_document
        self._deferred_document = None
        if document is not None:
            self._on_document(*document)

    def on_stop(self):
        self._stopped = True
        self._deferred_document = None
        self._cancel_pending()
        if self._picker is not None:
            self._picker.close()
        if self._file_popup is not None:
            self._file_popup.dismiss()
            self._file_popup = None


if __name__ == "__main__":
    GamaApp().run()
