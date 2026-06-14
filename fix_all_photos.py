import mysql.connector

conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='1234',  # твой пароль
    database='shoestore'
)
cursor = conn.cursor()

# Список всех артикулов и их фото из твоего Excel
photos = {
    'А112Т4': '1.jpg',
    'F635R4': '2.jpg',
    'H782T5': '3.jpg',
    'G783F5': '4.jpg',
    'J384T6': '5.jpg',
    'D572U8': '6.jpg',
    'F572H7': '7.jpg',
    'D329H3': '8.jpg',
    'B320R5': '9.jpg',
    'G432E4': '10.jpg',
    'S213E3': '11.jpg',
    'E482R4': '12.jpg',
    'S634B5': '13.jpg',
    'K345R4': '14.jpg',
    'O754F4': '15.jpg',
    'G531F4': '16.jpg',
    'J542F5': '17.jpg',
    'B431R5': '18.jpg',
    'P764G4': '19.jpg',
    'C436G5': '20.jpg',
    'F427R5': '21.jpg',
    'N457T5': '22.jpg',
    'D364R4': '23.jpg',
    'S326R5': '24.jpg',
    'L754R4': '25.jpg',
    'M542T5': '26.jpg',
    'D268G5': '27.jpg',
    'T324F5': '28.jpg',
    'K358H6': '29.jpg',
    'H535R5': '30.jpg',
}

# Обновляем только существующие артикулы
updated = 0
for article, photo in photos.items():
    cursor.execute("UPDATE Products SET PhotoPath = %s WHERE Article = %s AND PhotoPath IS NULL", (photo, article))
    if cursor.rowcount > 0:
        print(f"✅ {article} -> {photo}")
        updated += 1

conn.commit()
print(f"\n📸 Обновлено товаров: {updated}")

# Показываем все товары с фото
cursor.execute("SELECT Article, ProductName, PhotoPath FROM Products WHERE PhotoPath IS NOT NULL ORDER BY Article")
results = cursor.fetchall()
print(f"\n📋 Всего товаров с фото: {len(results)}")
for row in results:
    print(f"   {row[0]} - {row[2]}")

cursor.close()
conn.close()
print("\n🎉 Готово! Запускай приложение.")