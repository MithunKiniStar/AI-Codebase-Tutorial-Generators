import os
import yaml
from nodes import IdentifyAbstractions, AnalyzeRelationships

# Mock data to simulate files from repository
mock_files = [
    ("service1/UserService.java", "public class UserService { /* some code */ }"),
    ("service2/OrderService.java", "public class OrderService { /* some code */ }"),
    ("service3/ProductService.java", "public class ProductService { /* some code */ }")
]

# Create a shared store to simulate the flow
shared = {
    "files": mock_files
}

def test_identify_abstractions():
    print("\nTesting IdentifyAbstractions node...")
    node = IdentifyAbstractions()
    
    # Run the node
    prep_res = node.prep(shared)
    exec_res = node.exec(prep_res)
    node.post(shared, prep_res, exec_res)
    
    print("\nAbstractions result:")
    print(yaml.dump(shared["abstractions"]))
    
    # Basic validation
    assert "abstractions" in shared
    assert isinstance(shared["abstractions"], dict)
    assert "abstractions" in shared["abstractions"]
    print("✓ IdentifyAbstractions test passed")

def test_analyze_relationships():
    print("\nTesting AnalyzeRelationships node...")
    node = AnalyzeRelationships()
    
    # Run the node
    prep_res = node.prep(shared)
    exec_res = node.exec(prep_res)
    node.post(shared, prep_res, exec_res)
    
    print("\nRelationships result:")
    print(yaml.dump(shared["relationships"]))
    
    # Basic validation
    assert "relationships" in shared
    assert isinstance(shared["relationships"], dict)
    assert "summary" in shared["relationships"]
    assert "relationships" in shared["relationships"]
    print("✓ AnalyzeRelationships test passed")

if __name__ == "__main__":
    test_identify_abstractions()
    test_analyze_relationships() 