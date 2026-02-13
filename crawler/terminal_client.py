# terminal_client.py
import requests
import json
import sys
import os
from datetime import datetime

BASE_URL = "http://localhost:8000"

class KnowledgeSystemCLI:
    def __init__(self):
        self.session = requests.Session()
        self.running = True
        
    def clear_screen(self):
        """Clear terminal screen"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def print_header(self):
        """Print app header"""
        print("=" * 60)
        print("      🧠 KNOWLEDGE SYSTEM - TERMINAL INTERFACE")
        print("=" * 60)
        print()
    
    def print_menu(self):
        """Print main menu"""
        print("\n📋 MAIN MENU:")
        print("  1. 🔍 Search for information")
        print("  2. 📚 Crawl Wikipedia (add knowledge)")
        print("  3. 📊 Check system health")
        print("  4. 📄 View stored documents")
        print("  5. 🗑️  Clear all data")
        print("  6. ❌ Exit")
        print()
    
    def check_server(self):
        """Check if server is running"""
        try:
            response = self.session.get(f"{BASE_URL}/health", timeout=2)
            return response.status_code == 200
        except:
            return False
    
    def wait_for_enter(self):
        """Wait for user to press Enter"""
        input("\n📌 Press Enter to continue...")
    
    # ============= MENU OPTIONS =============
    
    def search_menu(self):
        """Option 1: Search for information"""
        self.clear_screen()
        self.print_header()
        print("🔍 SEARCH KNOWLEDGE BASE")
        print("-" * 60)
        
        query = input("📝 Enter your search query: ").strip()
        if not query:
            print("❌ Query cannot be empty!")
            self.wait_for_enter()
            return
        
        k = input("📊 Number of results (default 3): ").strip()
        k = int(k) if k.isdigit() else 3
        
        print("\n⚡ Searching...")
        
        payload = {
            "query": query,
            "k": k,
            "use_llm": False,
            "include_sources": ["local", "wikipedia"]
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/search", json=payload)
            
            if response.status_code == 200:
                data = response.json()
                
                print("\n✅ SEARCH RESULTS:")
                print("=" * 60)
                print(f"📌 Query: {data['query']}")
                print(f"⏱️  Time: {data['search_time']:.3f}s")
                print(f"📚 Results: {data['total_results']}")
                print("=" * 60)
                
                if data['results']:
                    for i, result in enumerate(data['results'], 1):
                        print(f"\n📄 RESULT {i}:")
                        print(f"   Title: {result.get('title', 'N/A')}")
                        print(f"   Source: {result.get('source', 'N/A')}")
                        print(f"   Score: {result.get('similarity_score', 0):.4f}")
                        
                        # Show content preview
                        content = result.get('content', '')
                        if content:
                            preview = content[:200] + "..." if len(content) > 200 else content
                            print(f"\n   Preview: {preview}")
                        print("-" * 40)
                else:
                    print("\n📭 No results found. Try crawling some knowledge first!")
                    print("   Use option 2 to crawl Wikipedia.")
            else:
                print(f"❌ Search failed: {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print("❌ Cannot connect to server. Make sure the server is running!")
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.wait_for_enter()
    
    def crawl_menu(self):
        """Option 2: Crawl Wikipedia"""
        self.clear_screen()
        self.print_header()
        print("📚 CRAWL WIKIPEDIA - ADD KNOWLEDGE")
        print("-" * 60)
        
        query = input("📝 Enter topic to crawl: ").strip()
        if not query:
            print("❌ Topic cannot be empty!")
            self.wait_for_enter()
            return
        
        print(f"\n⚡ Crawling Wikipedia for '{query}'...")
        
        payload = {
            "query": query,
            "sources": ["wikipedia"],
            "store_results": True
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/crawl", json=payload)
            
            if response.status_code == 200:
                data = response.json()
                
                print("\n✅ CRAWL RESULTS:")
                print("=" * 60)
                print(f"📌 Topic: {data['query']}")
                print(f"📚 Results found: {data['results_found']}")
                print(f"💾 Stored: {'Yes' if data['stored'] else 'No'}")
                print("=" * 60)
                
                if data.get('results'):
                    for i, result in enumerate(data['results'], 1):
                        print(f"\n📄 ARTICLE {i}:")
                        print(f"   Title: {result.get('title', 'N/A')}")
                        print(f"   Source: {result.get('source', 'N/A')}")
                        
                        content = result.get('content', '')
                        if content:
                            preview = content[:150] + "..." if len(content) > 150 else content
                            print(f"\n   Preview: {preview}")
                else:
                    print("\n❌ No results found on Wikipedia.")
            else:
                print(f"❌ Crawl failed: {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print("❌ Cannot connect to server. Make sure the server is running!")
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.wait_for_enter()
    
    def health_menu(self):
        """Option 3: Check system health"""
        self.clear_screen()
        self.print_header()
        print("📊 SYSTEM HEALTH")
        print("-" * 60)
        
        try:
            response = self.session.get(f"{BASE_URL}/health")
            
            if response.status_code == 200:
                data = response.json()
                
                print(f"\n✅ Status: {data['status']}")
                print(f"🕐 Time: {data['timestamp']}")
                print(f"📚 Documents: {data['documents_count']}")
                print(f"🔢 Vector size: {data['vector_size']}")
                
                print("\n🔧 COMPONENTS:")
                print("-" * 40)
                components = data.get('components', {})
                for component, status in components.items():
                    icon = "✅" if status else "❌"
                    print(f"  {icon} {component}")
                    
            else:
                print(f"❌ Health check failed: {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print("❌ Cannot connect to server. Make sure the server is running!")
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.wait_for_enter()
    
    def view_documents_menu(self):
        """Option 4: View stored documents"""
        self.clear_screen()
        self.print_header()
        print("📄 STORED DOCUMENTS")
        print("-" * 60)
        
        try:
            # Get health info first
            response = self.session.get(f"{BASE_URL}/health")
            
            if response.status_code == 200:
                data = response.json()
                doc_count = data['documents_count']
                
                print(f"\n📚 Total documents: {doc_count}")
                
                if doc_count == 0:
                    print("\n📭 No documents stored yet.")
                    print("   Use option 2 to crawl Wikipedia and add documents!")
                else:
                    print("\n🔍 To view specific documents, search for them using option 1.")
                    print(f"   You have {doc_count} documents in the database.")
                    
                    # Try a generic search to show some documents
                    print("\n📋 Recent documents (from search):")
                    payload = {
                        "query": "",  # Empty query returns random results
                        "k": 5,
                        "use_llm": False,
                        "include_sources": ["local"]
                    }
                    
                    search_response = self.session.post(f"{BASE_URL}/search", json=payload)
                    if search_response.status_code == 200:
                        search_data = search_response.json()
                        for i, result in enumerate(search_data.get('results', []), 1):
                            print(f"\n  {i}. {result.get('title', 'Untitled')}")
                            print(f"     Source: {result.get('source', 'Unknown')}")
                            print(f"     Score: {result.get('similarity_score', 0):.3f}")
            else:
                print(f"❌ Failed to get document count: {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print("❌ Cannot connect to server. Make sure the server is running!")
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.wait_for_enter()
    
    def clear_data_menu(self):
        """Option 5: Clear all data"""
        self.clear_screen()
        self.print_header()
        print("🗑️  CLEAR ALL DATA")
        print("-" * 60)
        
        print("\n⚠️  WARNING: This will delete ALL stored documents and vectors!")
        confirm = input("\nType 'DELETE' to confirm: ").strip()
        
        if confirm == "DELETE":
            # Delete FAISS files
            try:
                if os.path.exists('data/faiss.index'):
                    os.remove('data/faiss.index')
                if os.path.exists('data/faiss_metadata.json'):
                    os.remove('data/faiss_metadata.json')
                print("\n✅ All data cleared successfully!")
            except Exception as e:
                print(f"\n❌ Error clearing data: {e}")
        else:
            print("\n❌ Cancelled - no data was deleted.")
        
        self.wait_for_enter()
    
    def exit_menu(self):
        """Option 6: Exit"""
        self.clear_screen()
        self.print_header()
        print("👋 Thank you for using Knowledge System!")
        print("\nGoodbye!")
        self.running = False
    
    # ============= MAIN LOOP =============
    
    def run(self):
        """Main application loop"""
        while self.running:
            self.clear_screen()
            self.print_header()
            
            # Check server status
            if not self.check_server():
                print("⚠️  WARNING: Server is not running!")
                print("   Start the server with: uvicorn main:app --reload")
                print("   Then run this client again.\n")
                
                choice = input("Press Enter to exit... ")
                break
            
            self.print_menu()
            
            choice = input("👉 Enter your choice (1-6): ").strip()
            
            if choice == '1':
                self.search_menu()
            elif choice == '2':
                self.crawl_menu()
            elif choice == '3':
                self.health_menu()
            elif choice == '4':
                self.view_documents_menu()
            elif choice == '5':
                self.clear_data_menu()
            elif choice == '6':
                self.exit_menu()
            else:
                print("\n❌ Invalid choice! Please enter 1-6.")
                self.wait_for_enter()

# ============= MAIN =============

def main():
    """Main entry point"""
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=2)
        if response.status_code == 200:
            cli = KnowledgeSystemCLI()
            cli.run()
        else:
            print("❌ Server is not responding correctly!")
            print("   Make sure the server is running at http://localhost:8000")
    except requests.exceptions.ConnectionError:
        print("=" * 60)
        print("❌ ERROR: Cannot connect to Knowledge System server!")
        print("=" * 60)
        print("\n📋 TO START THE SERVER:")
        print("   1. Open a NEW terminal window")
        print("   2. Activate virtual environment:")
        print("      myenv\\Scripts\\activate")
        print("   3. Start the server:")
        print("      uvicorn main:app --reload")
        print("\n   4. Then run this client again in the CURRENT terminal")
        print("=" * 60)

if __name__ == "__main__":
    main()