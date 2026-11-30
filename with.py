def apply_discount(price, discount=10):

    final_price = price * (1 - discount / 100)
    return final_price

print(apply_discount(1000, 20))

print(apply_discount(1000))