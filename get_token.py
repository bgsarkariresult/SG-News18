"""PC पर एक बार चलाएँ: python get_token.py  (उसी फ़ोल्डर में client_secrets.json रखें)
बनी हुई token.json का पूरा text GitHub secret YT_TOKEN_JSON में डालें।
token.json और client_secrets.json को रिपो में कभी commit न करें।
"""
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",  # comment करना
    "https://www.googleapis.com/auth/youtube.upload",  # upload
    "https://www.googleapis.com/auth/youtube",         # title बदलना
]

flow = InstalledAppFlow.from_client_secrets_file("client_secrets.json", SCOPES)
creds = flow.run_local_server(port=0)
with open("token.json", "w", encoding="utf-8") as f:
    f.write(creds.to_json())
print("token.json बन गई।")
