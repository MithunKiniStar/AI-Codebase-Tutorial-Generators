from nodes import FetchRepo, IdentifyAbstractions, AnalyzeRelationships, OrderChapters, WriteChapters, CombineTutorial
import os

# Initialize shared store with Bitbucket repository configuration
shared = {
    "repo_url": "https://bitbucket.org/atlassian/spring-boot-e-commerce",
    "project_name": "spring-boot-e-commerce",
    "include_patterns": ["*.java"],
    "exclude_patterns": ["**/test/*"],
    "max_file_size": 100000,  # 100KB
    "output_dir": "output",
    "language": "english",
    "bitbucket_token": os.environ.get("BITBUCKET_APP_PASSWORD")  # Get app password from environment variable
}

def run_flow():
    # Check Bitbucket credentials
    username = os.environ.get("BITBUCKET_USERNAME")
    app_password = os.environ.get("BITBUCKET_APP_PASSWORD")
    
    if not username or not app_password:
        print("\nError: Bitbucket credentials not set. Please set these environment variables:")
        print("- BITBUCKET_USERNAME: Your Bitbucket username")
        print("- BITBUCKET_APP_PASSWORD: Your Bitbucket app password")
        print("\nTo create an app password:")
        print("1. Go to Bitbucket Settings > App passwords")
        print("2. Click 'Create app password'")
        print("3. Give it a name and select 'Repository: Read' permission")
        print("4. Copy the generated password")
        print("\nThen set the environment variables:")
        print("export BITBUCKET_USERNAME=your_username")
        print("export BITBUCKET_APP_PASSWORD=your_app_password")
        return
    
    print("\n1. Fetching repository...")
    fetch_node = FetchRepo()
    fetch_node.run(shared)
    print(f"Found {len(shared['files'])} files")

    if len(shared['files']) == 0:
        print("\nError: No files were fetched. Please check:")
        print("1. The repository URL is correct")
        print("2. Your Bitbucket credentials are valid")
        print("3. The repository is accessible")
        return

    print("\n2. Identifying abstractions...")
    abstractions_node = IdentifyAbstractions()
    abstractions_node.run(shared)
    print("\nAbstractions found:")
    print(yaml.dump(shared["abstractions"]))

    print("\n3. Analyzing relationships...")
    relationships_node = AnalyzeRelationships()
    relationships_node.run(shared)
    print("\nRelationships found:")
    print(yaml.dump(shared["relationships"]))

    print("\nFlow completed successfully!")

if __name__ == "__main__":
    import yaml
    run_flow() 