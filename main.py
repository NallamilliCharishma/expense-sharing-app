from fastapi import FastAPI, Request, Form

from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from typing import List, Dict
import uvicorn

app = FastAPI()

# In-memory database
users = {}
groups = {}
expenses = {}

templates = Jinja2Templates(directory="templates")


def calculate_balances(group_id):
    balance_sheet = {}
    group_expenses = expenses.get(group_id, [])
    group_members = groups[group_id]["members"]
    
    for member in group_members:
        balance_sheet[member] = 0.0
    
    for exp in group_expenses:
        payer = exp["payer"]
        split_type = exp["split_type"]
        amounts = exp["amounts"]
        
        if split_type == "equal":
            equal_amount = exp["total"] / len(group_members)
            for member in group_members:
                if member != payer:
                    balance_sheet[member] -= equal_amount
                    balance_sheet[payer] += equal_amount
        elif split_type == "exact":
            for member, amount in amounts.items():
                if member != payer:
                    balance_sheet[member] -= amount
                    balance_sheet[payer] += amount
        elif split_type == "percentage":
            for member, perc in amounts.items():
                share = exp["total"] * perc / 100
                if member != payer:
                    balance_sheet[member] -= share
                    balance_sheet[payer] += share
    return balance_sheet


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return HTMLResponse(content="""
    <html>
    <head>
    <title>Expense Sharing App</title>
    <style>
        body { font-family: Arial; background: #f2f2f2; margin: 0; padding: 0;}
        .container { width: 60%; margin: auto; background: white; padding: 20px; margin-top: 30px; border-radius: 10px; box-shadow: 2px 2px 12px #aaa;}
        h1 { text-align: center; color: #333; }
        form { margin: 20px 0; }
        input, select { padding: 8px; margin: 5px 0; width: 100%; }
        button { padding: 10px 20px; background: #28a745; color: white; border: none; border-radius: 5px; cursor: pointer;}
        button:hover { background: #218838; }
        a { text-decoration: none; color: #007bff;}
    </style>
    </head>
    <body>
    <div class="container">
    <h1>Expense Sharing App</h1>
    <h2>Create User</h2>
    <form action="/create_user" method="post">
        <input type="text" name="username" placeholder="Enter username" required>
        <button type="submit">Create User</button>
    </form>
    <h2>Create Group</h2>
    <form action="/create_group" method="post">
        <input type="text" name="groupname" placeholder="Enter group name" required>
        <input type="text" name="members" placeholder="Members (comma separated)" required>
        <button type="submit">Create Group</button>
    </form>
    <h2>Add Expense</h2>
    <form action="/add_expense" method="post">
        <input type="text" name="group_id" placeholder="Group Name" required>
        <input type="text" name="payer" placeholder="Payer Username" required>
        <input type="number" step="0.01" name="total" placeholder="Total Amount" required>
        <select name="split_type">
            <option value="equal">Equal</option>
            <option value="exact">Exact</option>
            <option value="percentage">Percentage</option>
        </select>
        <input type="text" name="amounts" placeholder="Amounts/Percentages as JSON e.g. {'user1':50,'user2':50}">
        <button type="submit">Add Expense</button>
    </form>
    <h2>View Balances</h2>
    <form action="/balances" method="get">
        <input type="text" name="group_id" placeholder="Group Name" required>
        <button type="submit">View Balances</button>
    </form>
    </div>
    </body>
    </html>
    """)

@app.post("/create_user")
async def create_user(username: str = Form(...)):
    if username not in users:
        users[username] = {}
    return RedirectResponse("/", status_code=303)

@app.post("/create_group")
async def create_group(groupname: str = Form(...), members: str = Form(...)):
    member_list = [m.strip() for m in members.split(",")]
    groups[groupname] = {"members": member_list}
    expenses[groupname] = []
    return RedirectResponse("/", status_code=303)

@app.post("/add_expense")
async def add_expense(group_id: str = Form(...), payer: str = Form(...), total: float = Form(...), split_type: str = Form(...), amounts: str = Form("")):
    amt_dict = {}
    if amounts:
        try:
            amt_dict = eval(amounts)
        except:
            amt_dict = {}
    expenses[group_id].append({
        "payer": payer,
        "total": total,
        "split_type": split_type,
        "amounts": amt_dict
    })
    return RedirectResponse("/", status_code=303)

@app.get("/balances", response_class=HTMLResponse)
async def view_balances(group_id: str):
    balance_sheet = calculate_balances(group_id)
    html = f"<h1>Balances for Group: {group_id}</h1><ul>"
    for user, balance in balance_sheet.items():
        html += f"<li>{user}: {'Owes' if balance<0 else 'Gets'} {abs(balance):.2f}</li>"
    html += "</ul><a href='/'>Go Back</a>"
    return HTMLResponse(html)


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
