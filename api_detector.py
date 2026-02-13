# import requests
# from urllib.parse import urljoin

# COMMON_PATHS = [
#     "/api",
#     "/api/",
#     "/api/v1",
#     "/api/v2",
#     "/docs",
#     "/developers",
#     "/developer",
#     "/openapi.json",
#     "/swagger.json",
#     "/swagger",
# ]

# def check_robots(domain):
#     try:
#         url = urljoin(domain, "/robots.txt")
#         response = requests.get(url, timeout=5)
#         if response.status_code == 200:
#             print("\n[robots.txt found]")
#             if "/api" in response.text:
#                 print("→ '/api' mentioned in robots.txt")
#         else:
#             print("\nNo robots.txt found")
#     except:
#         print("\nrobots.txt check failed")

# def check_common_paths(domain):
#     print("\n[Checking common API paths]")
#     for path in COMMON_PATHS:
#         try:
#             full_url = urljoin(domain, path)
#             response = requests.get(full_url, timeout=5)

#             if response.status_code == 200:
#                 content_type = response.headers.get("Content-Type", "")
#                 print(f"✔ Possible endpoint: {full_url}")

#                 if "application/json" in content_type:
#                     print("   → Returns JSON (likely API)")
#                 if "openapi" in response.text.lower() or "swagger" in response.text.lower():
#                     print("   → OpenAPI/Swagger detected")
#         except:
#             pass

# def check_api_subdomain(domain):
#     try:
#         base = domain.replace("https://", "").replace("http://", "")
#         api_domain = f"https://api.{base}"
#         response = requests.get(api_domain, timeout=5)

#         if response.status_code == 200:
#             print(f"\n✔ API subdomain detected: {api_domain}")
#     except:
#         pass

# def main():
#     domain = input("Enter domain (include https://): ")
    
#     check_robots(domain)
#     check_common_paths(domain)
#     check_api_subdomain(domain)

#     print("\nScan complete.")

# if __name__ == "__main__":
#     main()
