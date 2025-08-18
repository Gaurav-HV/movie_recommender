import requests, certifi

url = "https://api.themoviedb.org/3/search/movie"
headers = {
    "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiI2MmMyZGZiMDAxZGNkYzA4ZDUzNzM3NmRjNGM4ZmVlZCIsIm5iZiI6MTc1NTQzNDE0MC44OTY5OTk4LCJzdWIiOiI2OGExY2M5YzIzMTU3NmI5NjQ2MWMwZGMiLCJzY29wZXMiOlsiYXBpX3JlYWQiXSwidmVyc2lvbiI6MX0.dmmbCVg7OJKwMR-N3x5et0tbZF-uHtj77aJnMK7Vej8"
}
r = requests.get(
    url,
    headers=headers,
    params={"query": "The Dark Knight"},
    timeout=10,
    verify=certifi.where()
)
print(r.status_code, r.text[:200])
