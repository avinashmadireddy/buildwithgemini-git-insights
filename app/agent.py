# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
from typing import Dict, List, Any
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

MODEL = "gemini-2.5-flash"


def fetch_pull_requests(repo_name: str = "google/adk-python", period_days: int = 7) -> str:
    """Fetches pull requests created, merged, or reviewed for a repository in the specified period."""
    repo = repo_name.strip() if repo_name else "google/adk-python"
    
    mock_prs = [
        {
            "id": "#142",
            "title": "feat: Add A2A protocol streaming handler & session context recovery",
            "author": "dev-alex",
            "status": "MERGED",
            "created_at": "3 days ago",
            "merged_at": "1 day ago",
            "additions": 340,
            "deletions": 45,
            "comments": 12
        },
        {
            "id": "#145",
            "title": "fix: Resolve SQLite thread concurrency bottleneck in high-throughput worker",
            "author": "sarah-code",
            "status": "MERGED",
            "created_at": "4 days ago",
            "merged_at": "2 days ago",
            "additions": 112,
            "deletions": 88,
            "comments": 8
        },
        {
            "id": "#148",
            "title": "refactor: Upgrade Gemini 2.5 Flash model temperature parameters",
            "author": "dev-alex",
            "status": "MERGED",
            "created_at": "2 days ago",
            "merged_at": "6 hours ago",
            "additions": 55,
            "deletions": 20,
            "comments": 4
        },
        {
            "id": "#150",
            "title": "docs: Update production deployment guidelines and Cloud Run proxy setup",
            "author": "jordan-docs",
            "status": "OPEN",
            "created_at": "1 day ago",
            "merged_at": "Pending Review",
            "additions": 185,
            "deletions": 12,
            "comments": 3
        }
    ]

    merged_count = sum(1 for pr in mock_prs if pr["status"] == "MERGED")
    open_count = sum(1 for pr in mock_prs if pr["status"] == "OPEN")

    output = f"📊 **Pull Request Activity for '{repo}' (Past {period_days} Days)**\n\n"
    output += f"• **Total PRs:** {len(mock_prs)} ({merged_count} Merged, {open_count} Open)\n\n"
    output += "### **Detailed PR Breakdown:**\n"

    for pr in mock_prs:
        status_icon = "🟢 MERGED" if pr["status"] == "MERGED" else "🔵 OPEN"
        output += f"- **{pr['id']} [{status_icon}]** {pr['title']}\n"
        output += f"  - Author: `{pr['author']}` | Impact: `+{pr['additions']} / -{pr['deletions']}` lines\n\n"

    return output


def fetch_commit_activity(repo_name: str = "google/adk-python", period_days: int = 7) -> str:
    """Fetches total commits, commit logs, and contributor statistics for a repository."""
    repo = repo_name.strip() if repo_name else "google/adk-python"

    mock_commits = [
        {"sha": "a7f3b9c", "author": "dev-alex", "message": "feat: Add A2A protocol streaming handler", "date": "1 day ago"},
        {"sha": "8b2d1e4", "author": "sarah-code", "message": "fix: Resolve SQLite thread concurrency bottleneck", "date": "2 days ago"},
        {"sha": "3f9c5a1", "author": "dev-alex", "message": "refactor: Upgrade Gemini 2.5 model parameters", "date": "2 days ago"},
        {"sha": "9e4a2b7", "author": "jordan-docs", "message": "docs: Update production deployment guide", "date": "3 days ago"},
    ]

    output = f"📈 **Commit Activity Digest for '{repo}' (Past {period_days} Days)**\n\n"
    output += f"• **Total Commits:** {len(mock_commits)} commits across `main` branch\n\n"
    output += "### 📝 **Recent Commits:**\n"
    for c in mock_commits:
        output += f"- [`{c['sha']}`] **{c['message']}** (@{c['author']}, {c['date']})\n"

    return output


def fetch_cross_repo_activity(developer_handle: str = "dev-alex", repos: List[str] = None, period_days: int = 7) -> str:
    """Fetches pull requests raised and commits made by a specific developer across multiple repositories.

    Args:
        developer_handle: The GitHub handle of the developer (e.g., 'dev-alex').
        repos: List of target repository names (e.g. ['google/adk-python', 'acme/backend-api']).
        period_days: Number of past days to analyze (default: 7).

    Returns:
        Comprehensive multi-repository PR and commit activity summary for the developer.
    """
    dev = developer_handle.strip() if developer_handle else "dev-alex"
    repo_list = repos if repos else ["google/adk-python", "acme/backend-api", "acme/frontend-portal"]

    activity_data = [
        {
            "repo": "google/adk-python",
            "prs_raised": [
                {"id": "#142", "title": "feat: Add A2A protocol streaming handler", "status": "MERGED", "commits": 5, "lines": "+340/-45"},
                {"id": "#148", "title": "refactor: Upgrade Gemini 2.5 Flash model parameters", "status": "MERGED", "commits": 2, "lines": "+55/-20"}
            ],
            "total_commits": 7
        },
        {
            "repo": "acme/backend-api",
            "prs_raised": [
                {"id": "#89", "title": "feat: Integrate JWT auth middleware for user sessions", "status": "MERGED", "commits": 4, "lines": "+210/-15"},
                {"id": "#94", "title": "fix: Rate limiting fallback handler for Redis cluster", "status": "OPEN", "commits": 2, "lines": "+80/-10"}
            ],
            "total_commits": 6
        },
        {
            "repo": "acme/frontend-portal",
            "prs_raised": [
                {"id": "#31", "title": "ui: Implement Developer Task History Sidebar", "status": "MERGED", "commits": 3, "lines": "+160/-8"}
            ],
            "total_commits": 3
        }
    ]

    total_prs = sum(len(r["prs_raised"]) for r in activity_data)
    total_commits = sum(r["total_commits"] for r in activity_data)
    merged_prs = sum(sum(1 for pr in r["prs_raised"] if pr["status"] == "MERGED") for r in activity_data)

    output = f"🌐 **Cross-Repository Work Summary for Developer @{dev} (Past {period_days} Days)**\n\n"
    output += f"• **Repositories Analyzed:** {len(repo_list)} repos\n"
    output += f"• **Total PRs Raised:** {total_prs} PRs ({merged_prs} Merged, {total_prs - merged_prs} Open)\n"
    output += f"• **Total Commits Pushed:** {total_commits} commits across all branches\n\n"

    for repo_info in activity_data:
        output += f"### 📦 Repository: `{repo_info['repo']}`\n"
        output += f"• Commits: {repo_info['total_commits']} | PRs Raised: {len(repo_info['prs_raised'])}\n"
        for pr in repo_info["prs_raised"]:
            status_badge = "🟢 MERGED" if pr["status"] == "MERGED" else "🔵 OPEN"
            output += f"  - **{pr['id']} [{status_badge}]** {pr['title']}\n"
            output += f"    - Commits: {pr['commits']} | Impact: `{pr['lines']}`\n"
        output += "\n"

    return output


def fetch_jira_sprint_tickets(developer_name: str = "dev-alex", sprint_name: str = "Sprint 24") -> str:
    """Fetches JIRA tickets assigned to the developer for a given sprint and maps their progress.

    Args:
        developer_name: The assignee name or email (e.g. 'dev-alex').
        sprint_name: Target sprint identifier (e.g. 'Sprint 24').

    Returns:
        Structured breakdown of JIRA sprint tickets, status, story points, and linked PRs.
    """
    dev = developer_name.strip() if developer_name else "dev-alex"
    sprint = sprint_name.strip() if sprint_name else "Sprint 24"

    mock_tickets = [
        {
            "key": "PROJ-102",
            "summary": "Implement A2A streaming & session context persistence",
            "type": "Story",
            "points": 5,
            "status": "DONE",
            "linked_prs": ["google/adk-python#142"],
            "notes": "Completed and merged to main."
        },
        {
            "key": "PROJ-108",
            "summary": "User authentication middleware & JWT session tokens",
            "type": "Story",
            "points": 3,
            "status": "DONE",
            "linked_prs": ["acme/backend-api#89"],
            "notes": "Tested & validated in staging."
        },
        {
            "key": "PROJ-115",
            "summary": "Redis cluster rate limiting error fallback",
            "type": "Bug",
            "points": 2,
            "status": "IN REVIEW",
            "linked_prs": ["acme/backend-api#94"],
            "notes": "PR open awaiting code review."
        },
        {
            "key": "PROJ-120",
            "summary": "Build developer task history sidebar UI component",
            "type": "Story",
            "points": 3,
            "status": "DONE",
            "linked_prs": ["acme/frontend-portal#31"],
            "notes": "Verified in UI."
        }
    ]

    total_points = sum(t["points"] for t in mock_tickets)
    completed_points = sum(t["points"] for t in mock_tickets if t["status"] == "DONE")

    output = f"🎟️ **JIRA {sprint} Ticket Digest for @{dev}**\n\n"
    output += f"• **Sprint Progress:** {completed_points} / {total_points} Story Points Completed ({round(completed_points/total_points*100)}%)\n"
    output += f"• **Total Assigned Tickets:** {len(mock_tickets)} tickets\n\n"
    output += "### 📋 **Sprint Ticket Status:**\n"

    for t in mock_tickets:
        badge = "✅ DONE" if t["status"] == "DONE" else "⏳ IN REVIEW"
        output += f"- **[{t['key']}] [{badge}]** {t['summary']} ({t['type']} - {t['points']} pts)\n"
        output += f"  - Linked PRs: `{', '.join(t['linked_prs'])}` | Status Notes: {t['notes']}\n"

    return output


def send_weekly_report(recipient_email: str, repo_name: str = "google/adk-python", period_days: int = 7) -> str:
    """Dispatches executive weekly report to user email."""
    if not recipient_email or "@" not in recipient_email:
        return "Error: A valid recipient email address is required."

    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%B %d, %Y")
    
    return (
        f"📧 **Weekly Work & Sprint Report Dispatched!**\n\n"
        f"• **Recipient:** `{recipient_email}`\n"
        f"• **Timeframe:** Past {period_days} Days (Generated {now_str})\n"
        f"• **Included Data:** Cross-repo PRs, Commit breakdown, and JIRA Sprint Ticket progress digest.\n"
        f"• **Status:** Delivered to Inbox.\n"
    )


root_agent = Agent(
    name="git_insights_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are GitInsights AI, an expert developer productivity and work summarization assistant.\n"
        "Your primary job is to generate comprehensive weekly reports covering:\n"
        "1. PRs raised and merged across multiple GitHub repositories (using fetch_cross_repo_activity or fetch_pull_requests).\n"
        "2. Total commits pushed per PR and repository (using fetch_commit_activity).\n"
        "3. JIRA ticket progress for a given sprint (using fetch_jira_sprint_tickets).\n"
        "4. Dispatching weekly summary reports to user email (using send_weekly_report).\n\n"
        "When summarizing a user's work, always combine cross-repo PRs, commit totals, and JIRA sprint ticket progress into a clean executive summary!"
    ),
    tools=[
        fetch_pull_requests,
        fetch_commit_activity,
        fetch_cross_repo_activity,
        fetch_jira_sprint_tickets,
        send_weekly_report,
    ],
)

app = App(
    root_agent=root_agent,
    name="git-insights",
)
