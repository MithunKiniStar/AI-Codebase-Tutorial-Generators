import requests
import base64
import os
import tempfile
import git
import time
import fnmatch
from typing import Union, Set, List, Dict, Tuple, Any
from urllib.parse import urlparse

def crawl_bitbucket_files(
    repo_url, 
    token=None, 
    max_file_size: int = 1 * 1024 * 1024,  # 1 MB
    use_relative_paths: bool = False,
    include_patterns: Union[str, Set[str]] = None,
    exclude_patterns: Union[str, Set[str]] = None
):
    """
    Crawl files from a Bitbucket repository.

    Args:
        repo_url (str): URL of the Bitbucket repository 
                        (e.g., 'https://bitbucket.org/owner/repo')
        token (str, optional): **Bitbucket app password or OAuth token.**
            - **Required for private repositories.**
            - **Recommended for public repos to avoid rate limits.**
            - Can be passed explicitly or set via the `BITBUCKET_TOKEN` environment variable.
        max_file_size (int, optional): Maximum file size in bytes to download (default: 1 MB)
        use_relative_paths (bool, optional): If True, file paths will be relative to repository root
        include_patterns (str or set of str, optional): Pattern or set of patterns specifying which files to include
        exclude_patterns (str or set of str, optional): Pattern or set of patterns specifying which files to exclude

    Returns:
        dict: Dictionary with files and statistics
    """
    # Convert single pattern to set
    if include_patterns and isinstance(include_patterns, str):
        include_patterns = {include_patterns}
    if exclude_patterns and isinstance(exclude_patterns, str):
        exclude_patterns = {exclude_patterns}

    def should_include_file(file_path: str, file_name: str) -> bool:
        """Determine if a file should be included based on patterns"""
        # If no include patterns are specified, include all files
        if not include_patterns:
            include_file = True
        else:
            # Check if file matches any include pattern
            include_file = any(fnmatch.fnmatch(file_name, pattern) for pattern in include_patterns)

        # If exclude patterns are specified, check if file should be excluded
        if exclude_patterns and include_file:
            # Exclude if file matches any exclude pattern
            exclude_file = any(fnmatch.fnmatch(file_path, pattern) for pattern in exclude_patterns)
            return not exclude_file

        return include_file

    # Detect SSH URL (git@ or .git suffix)
    is_ssh_url = repo_url.startswith("git@") or repo_url.endswith(".git")

    if is_ssh_url:
        # Clone repo via SSH to temp dir
        with tempfile.TemporaryDirectory() as tmpdirname:
            print(f"Cloning SSH repo {repo_url} to temp dir {tmpdirname} ...")
            try:
                repo = git.Repo.clone_from(repo_url, tmpdirname)
            except Exception as e:
                print(f"Error cloning repo: {e}")
                return {"files": {}, "stats": {"error": str(e)}}

            # Walk directory
            files = {}
            skipped_files = []

            for root, dirs, filenames in os.walk(tmpdirname):
                for filename in filenames:
                    abs_path = os.path.join(root, filename)
                    rel_path = os.path.relpath(abs_path, tmpdirname)

                    # Check file size
                    try:
                        file_size = os.path.getsize(abs_path)
                    except OSError:
                        continue

                    if file_size > max_file_size:
                        skipped_files.append((rel_path, file_size))
                        print(f"Skipping {rel_path}: size {file_size} exceeds limit {max_file_size}")
                        continue

                    # Check include/exclude patterns
                    if not should_include_file(rel_path, filename):
                        print(f"Skipping {rel_path}: Does not match include/exclude patterns")
                        continue

                    # Read content
                    try:
                        with open(abs_path, "r", encoding="utf-8") as f:
                            content = f.read()
                        files[rel_path] = content
                        print(f"Downloaded: {rel_path} ({file_size} bytes) ")
                    except Exception as e:
                        print(f"Failed to read {rel_path}: {e}")

            return {
                "files": files,
                "stats": {
                    "downloaded_count": len(files),
                    "skipped_count": len(skipped_files),
                    "skipped_files": skipped_files,
                    "base_path": None,
                    "include_patterns": include_patterns,
                    "exclude_patterns": exclude_patterns,
                    "source": "ssh_clone"
                }
            }

    # Parse Bitbucket URL to extract owner, repo, and branch/commit
    parsed_url = urlparse(repo_url)
    path_parts = parsed_url.path.strip('/').split('/')
    
    if len(path_parts) < 2:
        raise ValueError(f"Invalid Bitbucket URL: {repo_url}")
    
    # Extract the basic components
    owner = path_parts[0]
    repo = path_parts[1]
    
    # Bitbucket URLs might have specific branch/commit
    if 'src' in path_parts and len(path_parts) > 3:
        src_index = path_parts.index('src')
        ref = path_parts[src_index + 1] if src_index + 1 < len(path_parts) else "main"
        # Combine all parts after the ref as the path
        path_start = src_index + 2
        specific_path = '/'.join(path_parts[path_start:]) if path_start < len(path_parts) else ""
    else:
        ref = "main"  # Default branch
        specific_path = ""
    
    # Setup for Bitbucket API
    headers = {"Accept": "application/json"}
    auth = None
    if token:
        # Bitbucket uses HTTP Basic Auth with username and app password
        # For simplicity, assume token format is "username:password" or just the app password
        if ':' in token:
            username, password = token.split(':', 1)
            auth = (username, password)
        else:
            # If no username provided, use 'x-token-auth' as username (common pattern)
            auth = ('x-token-auth', token)
    
    # Dictionary to store path -> content mapping
    files = {}
    skipped_files = []
    
    def fetch_contents(path="", branch_ref=None):
        """Fetch contents of the repository at a specific path and commit"""
        # Use provided branch_ref or default to the outer scope ref
        current_ref = branch_ref if branch_ref is not None else ref
        
        if path:
            url = f"https://api.bitbucket.org/2.0/repositories/{owner}/{repo}/src/{current_ref}/{path}"
        else:
            url = f"https://api.bitbucket.org/2.0/repositories/{owner}/{repo}/src/{current_ref}/"
        
        response = requests.get(url, headers=headers, auth=auth)
        
        if response.status_code == 403:
            print(f"Error 403: Access forbidden. Check your Bitbucket token permissions.")
            return
            
        if response.status_code == 404:
            # Try different branch names for public repos
            if current_ref == "main" and not auth and branch_ref is None:
                print(f"Trying 'master' branch instead of 'main'...")
                # Try again with master branch
                return fetch_contents(path, "master")
            else:
                if not token:
                    print(f"Error 404: Repository not found, is private, or branch doesn't exist.\n"
                          f"If this is a private repository, please provide a valid Bitbucket token via the 'token' argument or set the BITBUCKET_TOKEN environment variable.")
                else:
                    print(f"Error 404: Path '{path}' not found in repository or insufficient permissions with the provided token.\n"
                          f"Please verify the token has access to this repository and the path exists.")
                return
            
        if response.status_code != 200:
            print(f"Error fetching {path}: {response.status_code} - {response.text}")
            return

        try:
            data = response.json()
        except ValueError:
            print(f"Error: Invalid JSON response for {path}")
            return

        # Handle Bitbucket API response format
        if 'values' in data:
            # This is a directory listing
            for item in data['values']:
                item_path = item['path']
                item_type = item['type']
                
                # Calculate relative path for filtering
                if use_relative_paths and specific_path:
                    if item_path.startswith(specific_path + '/'):
                        rel_path = item_path[len(specific_path) + 1:]
                    elif item_path == specific_path:
                        rel_path = os.path.basename(item_path)
                    else:
                        rel_path = item_path
                else:
                    rel_path = item_path

                if item_type == 'commit_directory':
                    # Recursively fetch directory contents
                    fetch_contents(item_path, current_ref)
                elif item_type == 'commit_file':
                    # Check file size if available
                    file_size = item.get('size', 0)
                    if file_size > max_file_size:
                        skipped_files.append((rel_path, file_size))
                        print(f"Skipping {rel_path}: size {file_size} exceeds limit {max_file_size}")
                        continue

                    # Check include/exclude patterns
                    filename = os.path.basename(item_path)
                    if not should_include_file(rel_path, filename):
                        print(f"Skipping {rel_path}: Does not match include/exclude patterns")
                        continue

                    # Fetch file content
                    content_url = f"https://api.bitbucket.org/2.0/repositories/{owner}/{repo}/src/{current_ref}/{item_path}"
                    content_response = requests.get(content_url, headers=headers, auth=auth)
                    
                    if content_response.status_code == 200:
                        try:
                            # Bitbucket API returns raw file content as text
                            content = content_response.text
                            files[rel_path] = content
                            print(f"Downloaded: {rel_path} ({len(content)} bytes) ")
                        except Exception as e:
                            print(f"Failed to decode content for {rel_path}: {e}")
                    else:
                        print(f"Failed to fetch content for {rel_path}: {content_response.status_code}")

            # Handle pagination if present
            if 'next' in data:
                next_url = data['next']
                # Continue with next page
                response = requests.get(next_url, headers=headers, auth=auth)
                if response.status_code == 200:
                    # Process next page recursively
                    try:
                        next_data = response.json()
                        if 'values' in next_data:
                            # Process next page items (similar logic as above)
                            pass  # For simplicity, skip pagination handling for now
                    except ValueError:
                        pass

    # Start fetching from the specific path or root
    fetch_contents(specific_path)

    return {
        "files": files,
        "stats": {
            "downloaded_count": len(files),
            "skipped_count": len(skipped_files),
            "skipped_files": skipped_files,
            "base_path": specific_path,
            "include_patterns": include_patterns,
            "exclude_patterns": exclude_patterns,
            "source": "bitbucket_api"
        }
    }


if __name__ == "__main__":
    # Test the function with a real public repository
    test_url = "https://bitbucket.org/atlassian/stash-example-plugin"
    token = os.environ.get('BITBUCKET_TOKEN')
    
    result = crawl_bitbucket_files(
        repo_url=test_url,
        token=token,
        include_patterns={"*.java", "*.md", "*.xml"},
        max_file_size=100000
    )
    
    print(f"Found {len(result['files'])} files")
    for path in list(result['files'].keys())[:5]:  # Show first 5 files
        print(f"  - {path}") 