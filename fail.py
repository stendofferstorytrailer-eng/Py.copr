# Задание 3

names = ["Анна", "Иван", "Мария"]

try:
    index = int(input("Введите номер (индекс) человека: "))
    
    print(f"Вы выбрали: {names[index]}")

except IndexError:
    print("Человека с таким номером в списке нет")
    
except ValueError:
    print("Пожалуйста, введите корректное целое число")

# Задание 4

try:
    money = float(input("Введите сумму денег: "))
    days = int(input("Введите количество дней: "))
    
    daily_budget = money / days
    print(f"Ваш бюджет на день: {daily_budget:.2f}")

except ValueError:
    print("Вы ввели не число")

except ZeroDivisionError:
    print("Количество дней не может быть равно нулю")

