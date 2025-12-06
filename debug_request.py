import requests
import json

url = 'http://127.0.0.1:5000/api/info'
# "Me at the zoo" - oldest video, usually available
video_url = 'https://www.youtube.com/watch?v=jNQXAC9IVRw'

payload = {'url': video_url}
headers = {'Content-Type': 'application/json'}

try:
    print(f"Sending POST request to {url} with payload: {payload}")
    response = requests.post(url, json=payload, headers=headers)
    
    print(f"Status Code: {response.status_code}")
    
    try:
        data = response.json()
        print("JSON Response:")
        print(json.dumps(data, indent=2))
    except json.JSONDecodeError:
        print("Response is not valid JSON:")
        print(response.text)

except Exception as e:
    print(f"An error occurred: {e}")
