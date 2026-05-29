
import urllib.request, json
import os
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("EXPORT_TOKEN")


req = urllib.request.Request(

    'http://127.0.0.1:8000/api/v1/feedback/all',

    headers={'Authorization': 'Bearer ' + token}

)

data = json.loads(urllib.request.urlopen(req).read())

out = [

    {'text_feedback': f['text_feedback'], 'sentiment': f['sentiment']}

    for f in data

    if f.get('text_feedback') and f.get('sentiment')

]

json.dump(out, open('real_feedback.json', 'w'), indent=2)

print(f'Exported {len(out)} samples to real_feedback.json')

