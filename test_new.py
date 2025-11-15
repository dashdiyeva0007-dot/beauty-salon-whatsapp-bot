from twilio.rest import Client

sid = 'sizin ID'
token = 'sizin token '

client = Client(sid, token)
message = client.messages.create(
    body='Test',
    from_='whatsapp:',
    to='whatsapp:'
)
print(message.sid)