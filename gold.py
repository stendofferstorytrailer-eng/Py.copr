total_sum = 0.0 
item_count = 0

while True:
    price = float(input("Введите цену товара (или 0 для завершения): "))
    
    if price == 0:
        break
        
    if price < 0:
        print("Ошибка: цена не может быть отрицательной!")
        continue
    
    total_sum += price
    item_count += 1

print(f"Общая стоимость всех покупок: {total_sum}")
print(f"Количество пробитых товаров: {item_count}")