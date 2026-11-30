def process_command(command):
    match command:

        case "тревога":
            print("Экстренная остановка всех составов!")
            

        case "дождь" | "снег" | "туман":

        case ("задержка", train, minutes) if minutes > 30:
            print(f"Поезд {train} задержан критически, сообщить в депо")
            
        
        case ("задержка", train, minutes):
            print(f"Поезд {train} задержан на {minutes} мин")
            

        case ("платформа", number):
            print(f"Поезд направлен на платформу {number}")
            

        case unknown_command:
            print(f"Неизвестная команда: {unknown_command}")