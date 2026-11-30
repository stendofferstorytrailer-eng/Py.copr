# --- Задание 1 ---
cities = ["Москва", "Алматы", "Минск", "Ташкент"]
print(cities)
print(cities[-1])

# --- Задание 2 ---
subjects = ["Математика", "Физика", "Химия"]
subjects.append("Информатика")
subjects[1] = "История"
print(subjects)

# --- Задание 3 ---
marks = [5, 4, 3, 5, 5, 4]
total_marks = len(marks)
fives_count = marks.count(5)
print("Всего оценок", total_marks)
print("Пятерок", fives_count)