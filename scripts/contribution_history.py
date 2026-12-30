"""Export only the public daily contribution counts visible through the GitHub Actions token."""
import json
import subprocess
from datetime import datetime, timezone, date
from pathlib import Path

LOGIN = "Pedro98nt"
NOW = datetime.now(timezone.utc)
def gql(query, **variables):
    argv = ["gh", "api", "graphql", "-f", "query=" + query]
    for key, value in variables.items():
        argv += ["-f", key + "=" + value]
    result = subprocess.run(argv, check=True, capture_output=True, text=True)
    data = json.loads(result.stdout)
    if data.get("errors"):
        raise RuntimeError("GitHub returned GraphQL errors")
    return data["data"]["user"]

account = gql("query($login:String!){user(login:$login){createdAt}}", login=LOGIN)
first_year = int(account["createdAt"][:4])
query = """query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}"""
levels = {"NONE":0,"FIRST_QUARTILE":1,"SECOND_QUARTILE":2,"THIRD_QUARTILE":3,"FOURTH_QUARTILE":4}
years = {}
for year in range(first_year, NOW.year+1):
    start = f"{year}-01-01T00:00:00Z"
    end = f"{year}-12-31T23:59:59Z" if year < NOW.year else NOW.strftime("%Y-%m-%dT%H:%M:%SZ")
    calendar = gql(query, login=LOGIN, **{"from":start, "to":end})["contributionsCollection"]["contributionCalendar"]
    days = []
    for week in calendar["weeks"]:
        for day in week["contributionDays"]:
            dt = date.fromisoformat(day["date"])
            count = day["contributionCount"]
            if dt.year == year and count > 0:
                days.append([dt.isoformat(), count, levels[day["contributionLevel"]]])
    days.sort()
    total = sum(day[1] for day in days)
    if total != calendar["totalContributions"] or len({d[0] for d in days}) != len(days):
        raise ValueError(f"Calendar does not reconcile for {year}")
    years[str(year)] = {"total":total, "through":end[:10], "days":days}
    print(f"{year}: {total} contributions across {len(days)} active days")
payload = {"schema":1,"username":LOGIN,"generatedAt":NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),"years":years}
Path("contribution-history.json").write_text(json.dumps(payload,separators=(",",":")),encoding="utf-8")
