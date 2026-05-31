
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import random, csv, re
from pathlib import Path

def normalize(text):
    text = text.strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text

class Question:
    def __init__(self, qtype, question, options=None, answers=None):
        self.qtype = qtype
        self.question = question
        self.options = options or []
        self.answers = answers or []

def load_questions(path):
    with open(path, encoding="utf-8") as f:
        lines = [x.strip() for x in f.readlines()]

    questions = []
    i = 0

    while i < len(lines):
        if not lines[i]:
            i += 1
            continue

        if lines[i] == "MCQ":
            q = lines[i+1]
            options = lines[i+2:i+6]
            correct = options[int(lines[i+6])-1]
            random.shuffle(options)
            questions.append(Question("MCQ", q, options, [correct]))
            i += 7

        elif lines[i] == "TEXT":
            q = lines[i+1]
            answers = [normalize(x) for x in lines[i+2].split("|")]
            questions.append(Question("TEXT", q, [], answers))
            i += 3

    random.shuffle(questions)
    return questions


def validate_file(path):
    with open(path, encoding="utf-8") as f:
        raw_lines = f.readlines()

    if not raw_lines:
        return [(0, "File rỗng")]

    errors = []
    stripped = []
    line_map = []

    for idx, line in enumerate(raw_lines):
        s = line.strip()
        if s:
            stripped.append(s)
            line_map.append(idx + 1)

    if not stripped:
        return [(0, "File không chứa dữ liệu (chỉ có dòng trống)")]

    i = 0
    while i < len(stripped):
        orig = line_map[i]

        if stripped[i] == "MCQ":
            if i + 6 >= len(stripped):
                errors.append((orig, f"Thiếu dòng — MCQ cần 7 dòng, chỉ còn {len(stripped)-i}"))
                i += 1
                continue

            try:
                ans = int(stripped[i + 6])
                if ans < 1 or ans > 4:
                    errors.append((line_map[i + 6], f"Số đáp án đúng phải 1-4, nhận '{stripped[i + 6]}'"))
            except ValueError:
                errors.append((line_map[i + 6], f"Số đáp án đúng không hợp lệ: '{stripped[i + 6]}'"))

            i += 7

        elif stripped[i] == "TEXT":
            if i + 2 >= len(stripped):
                errors.append((orig, f"Thiếu dòng — TEXT cần 3 dòng, chỉ còn {len(stripped)-i}"))
                i += 1
                continue

            i += 3

        else:
            preview = stripped[i][:60]
            errors.append((orig, f"Dòng không hợp lệ: '{preview}' — chỉ chấp nhận MCQ hoặc TEXT"))
            i += 1

    return errors


class QuizApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Quiz Review App")
        self.root.geometry("900x650")

        self.questions = []
        self.index = 0
        self.results = []
        self.wrong_questions = []

        top = ttk.Frame(root)
        top.pack(fill="x", padx=10, pady=10)

        ttk.Button(top, text="Open TXT", command=self.open_file).pack(side="left")

        self.info = ttk.Label(top, text="")
        self.info.pack(side="right")

        self.status_bar = tk.Label(root, font=("Arial", 14), wraplength=850)
        self.status_bar.pack(pady=5)

        self.question_label = tk.Label(
            root,
            text="",
            wraplength=800,
            justify="left",
            font=("Arial", 16, "bold")
        )
        self.question_label.pack(padx=20, pady=20, anchor="w")

        self.answer_var = tk.StringVar()

        self.answer_frame = ttk.Frame(root)
        self.answer_frame.pack(fill="x", padx=20)

        self.radios = []
        for _ in range(4):
            rb = ttk.Radiobutton(self.answer_frame, variable=self.answer_var)
            self.radios.append(rb)

        self.entry = ttk.Entry(self.answer_frame, font=("Arial", 12))

        self.feedback = tk.Label(
            root,
            text="",
            justify="left",
            font=("Arial", 12)
        )
        self.feedback.pack(fill="x", padx=20, pady=20)

        self.action_btn = ttk.Button(root, text="Nộp", command=self.action)
        self.action_btn.pack(pady=10)

        self.submitted = False

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Text", "*.txt")])
        if not path:
            return

        errors = validate_file(path)
        if errors:
            msg = "Phát hiện lỗi trong file:\n\n"
            for line_no, err in errors:
                msg += f"  Dòng {line_no}: {err}\n"
            messagebox.showerror("Lỗi định dạng", msg)
            return

        self.questions = load_questions(path)
        self.results = [None] * len(self.questions)
        self.wrong_questions = []
        self.index = 0
        self.show_question()

    def update_status(self):
        chars = []
        for r in self.results:
            if r is None:
                chars.append("⬜")
            elif r:
                chars.append("🟩")
            else:
                chars.append("🟥")

        self.status_bar.config(text="".join(chars))

        correct = sum(1 for x in self.results if x is True)
        wrong = sum(1 for x in self.results if x is False)

        self.info.config(
            text=f"Đúng: {correct} | Sai: {wrong} | Câu {self.index+1}/{len(self.questions)}"
        )

    def show_question(self):
        self.submitted = False
        self.feedback.config(text="")

        q = self.questions[self.index]

        self.question_label.config(text=q.question)

        self.entry.pack_forget()

        for rb in self.radios:
            rb.pack_forget()

        if q.qtype == "MCQ":
            self.answer_var.set("")
            for i, op in enumerate(q.options):
                self.radios[i].config(text=op, value=op)
                self.radios[i].state(["!disabled"])
                self.radios[i].pack(anchor="w", pady=3)

        else:
            self.entry.delete(0, tk.END)
            self.entry.pack(fill="x")
            self.entry.config(state="normal")

        self.action_btn.config(text="Nộp")
        self.update_status()

    def submit(self):
        q = self.questions[self.index]

        if q.qtype == "MCQ":
            user = self.answer_var.get()
            correct = user == q.answers[0]

            for rb in self.radios:
                rb.state(["disabled"])

            correct_answer = q.answers[0]

        else:
            user = self.entry.get()
            self.entry.config(state="disabled")

            correct = normalize(user) in q.answers
            correct_answer = " | ".join(q.answers)

        self.results[self.index] = correct

        if not correct:
            self.wrong_questions.append(q)

        if correct:
            text = f"✓ Chính xác\n\nĐáp án đúng:\n{correct_answer}"
            self.feedback.config(text=text, fg="green")
        else:
            text = f"✗ Sai\n\nBạn trả lời:\n{user}\n\nĐáp án đúng:\n{correct_answer}"
            self.feedback.config(text=text, fg="red")

        self.submitted = True
        self.action_btn.config(text="Câu tiếp theo")
        self.update_status()

    def next_question(self):
        self.index += 1

        if self.index >= len(self.questions):
            self.finish()
            return

        self.show_question()

    def finish(self):
        correct = sum(1 for x in self.results if x)
        total = len(self.results)

        self.save_csv()

        if self.wrong_questions:
            replay = messagebox.askyesno(
                "Hoàn thành",
                f"Đúng {correct}/{total}\n\nHọc lại {len(self.wrong_questions)} câu sai?"
            )

            if replay:
                self.questions = self.wrong_questions[:]
                random.shuffle(self.questions)
                self.results = [None] * len(self.questions)
                self.wrong_questions = []
                self.index = 0
                self.show_question()
                return

        messagebox.showinfo("Hoàn thành", f"Đúng {correct}/{total}")

    def save_csv(self):
        Path("history").mkdir(exist_ok=True)

        file = Path("history") / f"result_{len(list(Path('history').glob('*.csv')))+1}.csv"

        with open(file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Question", "Correct"])

            for q, r in zip(self.questions, self.results):
                writer.writerow([q.question, r])

    def action(self):
        if not self.questions:
            return

        if not self.submitted:
            self.submit()
        else:
            self.next_question()

root = tk.Tk()
QuizApp(root)
root.mainloop()
