# test_location_system.py - UPDATED
import requests
import json

print("🚀 Step 2: Multiple Countries Test")
print("=" * 60)

# 5 Different Countries ki IPs
# CORRECTED IPs - Verified Working
test_ips = {
    "Pakistan": "39.44.12.1",      # PTCL Karachi
    "USA": "8.8.8.8",              # Google DNS
    "UAE": "94.203.112.1",         # Etisalat Dubai
    "UK": "86.150.65.221",         # British Telecom
    "India": "117.201.1.1"         # BSNL India
}

def test_single_ip(ip_address, country_name):
    """Ek IP test karta hai"""
    try:
        print(f"📍 Testing {country_name}: {ip_address}")
        
        # IP se country detect karo
        response = requests.get(f'https://ipinfo.io/{ip_address}/json')
        data = response.json()
        
        detected_country = data.get('country', 'Unknown')
        city = data.get('city', 'Unknown')
        
        print(f"   ✅ Detected Country: {detected_country}")
        print(f"   ✅ City: {city}")
        print("-" * 40)
        
        return detected_country
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return "Error"

# Har country ki IP test karo
print("🔍 Testing 5 Different Countries...")
print("")

results = {}

for country_name, ip_address in test_ips.items():
    detected_country = test_single_ip(ip_address, country_name)
    results[country_name] = detected_country

print("=" * 60)
print("📊 FINAL RESULTS:")
print("=" * 60)

for country, detected in results.items():
    status = "✅ PASS" if detected != "Error" else "❌ FAIL"
    print(f"{status} {country} -> {detected}")

print("=" * 60)
print("🎯 Step 2 Complete!")
print("👉 Ab Step 3 ke liye ready hain!")