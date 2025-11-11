import smtplib
server = smtplib.SMTP("smtp.gmail.com", 587, timeout=10)
server.starttls()
server.login("sandeshshinde752@gmail.com", "lyvfqrezdvydelli")
server.quit()
