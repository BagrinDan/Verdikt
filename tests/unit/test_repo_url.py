


from pydantic import ValidationError
import pytest

from app.models.requests.scan_request import ScanRequest

# ===========
#  Mock Data
# ===========
def make(
    repo_url: str = "https://github.com/user/repo",
    branch: str = "main",
    language: str = "python"
) -> ScanRequest:
    return ScanRequest(
        repo_url=repo_url,
        branch=branch,
        language=language
    )

# ==========================
#  Test 1: Github Repo field
# ==========================

# Test 1.1: 
# Test empty repo url: REJECTED
@pytest.mark.parametrize("empty", ["", " "])
def test_empty_repo_url_is_rejected(empty):
    with pytest.raises(ValidationError) as exc:
        make(repo_url=empty)

    assert "Enter a repository URL" in str(exc.value)

# Test 1.2: 
# Test repo url is stripped
def test_repo_url_is_stripped():
    request = make(repo_url="  https://github.com/user/repo  ")

    assert request.repo_url == "https://github.com/user/repo"   


# =========================
# Test 2: Valid Github repo
# =========================

# Test 2.1: 
# Test non git repo url: REJECTED
@pytest.mark.parametrize("url", [
    "https://google.com",                      
    "http://github.com/user/repo",             
    "https://github.com.evil.com/user/repo",   
    "git@github.com:user/repo.git",            
])
def test_non_git_repo_url_is_rejected(url):
    with pytest.raises(ValidationError) as exc:
        make(repo_url=url)

    assert "Only https GitHub/GitLab URLs are allowed" in str(exc.value)

# Test 2.2:
# Test non git repo url: ACCEPTED
@pytest.mark.parametrize("url", [
    "https://github.com/user/repo",
    "https://github.com/user/repo.git",       
    "https://github.com/user/repo/",          
    "https://github.com/adeyosemanputra/pygoat",  
    "https://gitlab.com/user/repo",
])
def test_git_repo_url_is_accepted(url):
    assert make(repo_url=url).repo_url == url

