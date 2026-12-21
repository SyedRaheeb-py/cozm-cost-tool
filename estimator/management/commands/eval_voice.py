import csv
import time
from pathlib import Path

from django.core.management.base import BaseCommand
from estimator.voice_intent import classify_with_keywords, classify_with_llm


class Command(BaseCommand):
    help = "Evaluate keyword and LLM voice intent classifiers against voice_intents.csv"

    def handle(self, *args, **options):
        csv_path = Path(__file__).resolve().parents[2] / "evals" / "voice_intents.csv"
        rows = []
        with csv_path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                phrase = (row.get("phrase") or "").strip()
                intent = (row.get("intent") or "").strip()
                tab = (row.get("tab") or "").strip() or None
                if phrase:
                    rows.append((phrase, intent, tab))

        if not rows:
            self.stdout.write("No eval rows found.")
            return

        kw_correct = 0
        kw_misses = []
        llm_correct = 0
        llm_answered = 0
        llm_no_answer = 0
        llm_misses = []

        for idx, (phrase, expected_intent, expected_tab) in enumerate(rows):
            expected = (expected_intent, expected_tab)

            kw_intent, kw_tab = classify_with_keywords(phrase)
            if kw_intent == expected_intent and kw_tab == expected_tab:
                kw_correct += 1
            else:
                kw_misses.append((phrase, expected, (kw_intent, kw_tab)))

            if idx > 0:
                time.sleep(4)

            llm_result = classify_with_llm(phrase)
            if llm_result is None:
                time.sleep(15)
                llm_result = classify_with_llm(phrase)

            if llm_result is None:
                llm_no_answer += 1
                llm_misses.append((phrase, expected, None))
            else:
                llm_answered += 1
                if llm_result[0] == expected_intent and llm_result[1] == expected_tab:
                    llm_correct += 1
                else:
                    llm_misses.append((phrase, expected, llm_result))

        total = len(rows)
        self.stdout.write(f"Keywords: {kw_correct}/{total} ({kw_correct / total:.1%})")
        for phrase, exp, got in kw_misses:
            self.stdout.write(f"  KW miss: {phrase!r} expected={exp} got={got}")

        if llm_answered:
            self.stdout.write(f"LLM: {llm_correct}/{llm_answered} ({llm_correct / llm_answered:.1%})")
        else:
            self.stdout.write("LLM: 0/0 (0.0%)")
        self.stdout.write(f"LLM no answer: {llm_no_answer}")
        for phrase, exp, got in llm_misses:
            self.stdout.write(f"  LLM miss: {phrase!r} expected={exp} got={got}")