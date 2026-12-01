import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from gama_pack_import import ImportSession, attach_local_store
from sirius_knowledge_exchange import ExchangeError

from runtime_mobile.core.event import MobileEvent
from runtime_mobile.core.event_types import MobileEventTypes
from runtime_mobile.envoy_client import create_beta_client
from gama_bridge_protocol import BridgeError
from runtime_mobile.knowledge_packs.kg_lookup import parse_school_question
from runtime_mobile.main import create_runtime


def format_result(result):
    status = result.get("status")

    if "help" in result:
        return (
            "Ahoj, som GAMA. Skús sa ma opýtať niečo zo školského balíka.\n\n"
            "• Čo vytvára fotosyntéza?\n"
            "• Povedz mi o aute\n"
            "• Povedz mi o myši\n\n"
            "Otázku napíš do poľa hore a stlač Enter alebo klikni na Odoslať. "
            "Ak má slovo viac významov, ponúknem ti možnosti."
        )

    if status == "initialized":
        return (
            "Ahoj, som GAMA. Čo by si sa chcel dozvedieť?\n\n"
            "Skús napríklad otázku „Čo vytvára fotosyntéza?“"
        )

    if status == "ok":
        rows = result.get("results")
        if rows is None and result.get("answer"):
            rows = [result]

        if rows:
            answers = []
            for row in rows:
                answer = row["answer"]
                if row.get("source"):
                    answer += f"\nZdroj: {row['source']}"
                answers.append(answer)
            return "Našla som túto odpoveď:\n\n" + "\n\n".join(answers)

    if status == "ambiguous":
        return "Ktorý význam máš na mysli? Klikni na jednu z možností."

    if status == "not_found":
        return result.get("message") or "K tejto otázke som nenašla odpoveď."

    if status == "unavailable":
        return (
            "Most BETA je teraz nedostupný. "
            "Otázky zo školského balíka môžeš ďalej posielať cez Odoslať."
        )

    if status == "invalid_input":
        return "Najprv napíš, čo chceš vyhľadať."

    if result.get("reason") == "unknown_event":
        return "Tejto otázke som nerozumela. Skús ju preformulovať alebo klikni na Pomoc."

    if result.get("message"):
        return result["message"]

    return "Podrobnosti o tomto výsledku nájdeš pod prepínačom Technické detaily."


def main(window=None, *, run_loop=True, data_dir=None):
    runtime = create_runtime()
    user_data = Path(data_dir) if data_dir is not None else Path(__file__).resolve().parent / 'private-data' / 'knowledge-packs'
    local_store = attach_local_store(runtime['context'], user_data)
    import_session = ImportSession(local_store, runtime['context'])
    core = runtime["runtime_core"]
    router = runtime["nl_router"]
    startup = core.initialize()
    ready = startup["status"] == "initialized"
    beta_client = None

    window = window if window is not None else tk.Tk()
    window.title("SIRIUS LOCAL AI GAMA – testovací panel")
    window.geometry("640x420")

    controls = ttk.Frame(window, padding=10)
    controls.pack(fill="x")

    input_row = ttk.Frame(window, padding=10)
    input_row.pack(fill="x")

    entry = ttk.Entry(input_row)
    entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

    choices = ttk.Frame(window, padding=(10, 0, 10, 0))
    output = tk.Text(window, wrap="word", padx=10, pady=10, state="disabled")
    output.pack(fill="both", expand=True)

    details = tk.BooleanVar(master=window, value=False)
    current_result = startup

    def render():
        if details.get():
            text = json.dumps(current_result, ensure_ascii=False, indent=2)
        else:
            text = format_result(current_result)

        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", text)
        output.configure(state="disabled")

    def show(result, question=""):
        nonlocal current_result
        current_result = result

        for button in choices.winfo_children():
            button.destroy()
        choices.pack_forget()

        if result.get("status") == "ambiguous" and question:
            parsed = parse_school_question(question)
            if parsed:
                entity, _ = parsed
                question_without_mark = question.rstrip("?").rstrip()
                prefix = question_without_mark[:-len(entity)]

                for candidate in result["candidates"]:
                    ttk.Button(
                        choices,
                        text=candidate,
                        command=lambda name=candidate: submit_question(
                            f"{prefix}{name}?"
                        ),
                    ).pack(side="left", padx=(0, 8), pady=(0, 8))

                choices.pack(fill="x", before=output)

        render()

    def submit_question(text):
        import_session.cancel()
        if beta_client is not None:
            beta_client.cancel_local()
        show(core.handle_event(router.route(text)), question=text)
        entry.delete(0, tk.END)
        entry.focus_set()

    def submit(event=None):
        text = entry.get().strip()
        if text and ready:
            submit_question(text)
        return "break"

    def show_help():
        event = MobileEvent(MobileEventTypes.SHOW_HELP, source="windows_dev_panel")
        show(core.handle_event(event))

    def show_runtime():
        show(core.get_info())
        if not details.get():
            output.configure(state="normal")
            output.delete("1.0", "end")
            output.insert(
                "1.0",
                "GAMA je pripravená na otázky." if ready
                else "GAMA sa nepodarilo pripraviť. Otvor Technické detaily.",
            )
            output.configure(state="disabled")

    def submit_beta():
        nonlocal beta_client
        try:
            if not ready:
                raise BridgeError('runtime_unavailable')
            if beta_client is None:
                beta_client = create_beta_client(runtime['context'])
            request = beta_client.prepare(entry.get())
            rid = request['request_id']
            first = messagebox.askyesno(
                'Povoliť jeden dotaz do BETA?',
                f"Akcia: čítanie slovenského grafu\nCieľ: BETA na tomto PC\n"
                f"Pojem: {request['entity']}\nPlatnosť: najviac 60 sekúnd.\n\nOdoslať tento dotaz?",
                parent=window,
            )
            result = beta_client.approve_send(rid, first)
            if result.get('status') == 'result_ready':
                second = messagebox.askyesno(
                    'Sprístupniť výsledok BETA?',
                    f"BETA pripravila výsledok pre pojem: {request['entity']}\n\n"
                    'Povoliť jeho načítanie a zobrazenie?', parent=window,
                )
                result = beta_client.approve_result(rid, second)
            if result.get('status') == 'denied':
                result['message'] = 'Požiadavka bola odmietnutá. Výsledok sa nezobrazil.'
            elif result.get('status') == 'not_found':
                result['message'] = 'BETA nemá k tomuto pojmu lokálnu odpoveď.'
            show(result)
        except BridgeError as exc:
            reason = str(exc)
            messages = {
                'pairing_required': 'GAMA a BETA ešte nemajú nastavené spárovanie na tomto PC.',
                'permission_denied': 'Aktuálny profil nemá povolené čítanie z BETA.',
                'consent_expired': 'Súhlas vypršal. Zadaj a potvrď novú požiadavku.',
                'invalid_entity': 'Napíš pojem s dĺžkou od 1 do 120 znakov.',
                'beta_unavailable': 'Most BETA je nedostupný. Skontroluj spustenie a spárovanie BETY.',
            }
            show({'status': 'blocked', 'reason': reason,
                  'message': messages.get(reason, 'Požiadavka bola zastavená. Je potrebné nové zadanie a potvrdenie.')})

    def import_pack():
        try:
            if not ready:
                raise ExchangeError('runtime_unavailable')
            if beta_client is not None:
                beta_client.cancel_local()
            import_session.cancel()
            selected = filedialog.askopenfilename(parent=window, title='Vyber lokálny balík z BETY',
                initialdir=str(Path(__file__).resolve().parent / 'private-data' / 'import-inbox'),
                filetypes=[('Znalostný balík JSON', '*.json')])
            if not selected:
                return
            preview = import_session.prepare(selected)
            replacement = (f"\nNahradí sa predchádzajúca snímka.\n"
                f"Odoberie sa entít: {preview['removed_entities']}; vzťahov: {preview['removed_relations']}.\n"
                if preview['previous_checksum'] is not None else '')
            approved = messagebox.askyesno('Uložiť poznatky do GAMY?',
                f"Súbor: {Path(selected).name}\nBalík: {preview['graph_id']}\n"
                f"Jazyk: {preview['language'].upper()}\n"
                f"Počet entít: {preview['entities']}\nPočet vzťahov: {preview['relations']}\n\n"
                + replacement + 'Poznatky zostanú uložené aj po zatvorení aplikácie.\n'
                'Vyberaj iba miestny balík, ktorého pôvod poznáš.\n\n'
                'Uložiť tento balík?', parent=window)
            show(import_session.approve(preview['request_id'], approved))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            import_session.cancel()
            messages = {'permission_denied': 'Aktuálny profil nemá povolený import.',
                'consent_expired': 'Potvrdenie vypršalo. Vyber balík znova.',
                'previous_version_conflict': 'Uložené údaje sa zmenili. Vyber balík znova.',
                'graph_identity_conflict': 'Pre tento jazyk je uložený iný graf. Import bol zastavený.'}
            show({'status': 'error', 'reason': str(exc), 'message': messages.get(str(exc),
                'Balík sa nepodarilo overiť alebo uložiť. Predchádzajúce poznatky zostali zachované.')})

    help_button = ttk.Button(controls, text="Pomoc", command=show_help)
    help_button.pack(side="left", padx=(0, 8))
    if not ready:
        help_button.state(["disabled"])

    ttk.Button(controls, text="Stav Runtime", command=show_runtime).pack(side="left")
    import_button = ttk.Button(controls, text='Importovať balík', command=import_pack)
    import_button.pack(side='left', padx=(8, 0))
    if not ready:
        import_button.state(['disabled'])
    ttk.Checkbutton(
        controls, text="Technické detaily", variable=details, command=render
    ).pack(side="right")

    send_button = ttk.Button(input_row, text="Odoslať", command=submit)
    send_button.pack(side="left")

    ttk.Button(
        input_row,
        text="Čítať z BETA",
        command=submit_beta,
    ).pack(side="left", padx=(8, 0))

    for control in (entry, send_button):
        control.bind("<Return>", submit)
        control.bind("<KP_Enter>", submit)

    entry.focus_set()
    show(startup)
    if run_loop:
        window.mainloop()
    return {'window': window, 'runtime': runtime, 'import_pack': import_pack, 'entry': entry,
            'submit': submit, 'output': output, 'local_store': local_store}


if __name__ == "__main__":
    main()

