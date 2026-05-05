# main.py
from typing import List
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from Models.RegisterRequest import RegisterRequest
from Models.User import User
from Models.Event import Event
from Models.MilitaryService import MilitaryService
from Models.TokenUser import TokenUser
from Models.LoginRequest import LoginRequest

import db_ops
import auth

BRANCHES = ["All", "Army", "Navy", "Air Force", "Marines", "Coast Guard"]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite's default port
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get endpoints
@app.get("/services") # Works
def get_military_service(current_user: TokenUser = Depends(db_ops.get_user)) -> List[MilitaryService]:
    results = db_ops.get_veteran_services(user_id=current_user.id)
    
    service_list = []
    for service in results:
        service = MilitaryService(
            id=service["Id"],
            branch=service["Branch"],
            year_start=service["YearStart"],
            year_end=service["YearEnd"]
        )
        service_list.append(service)

    return service_list

@app.get("/veteran") # Works
def get_data(current_user: TokenUser = Depends(db_ops.get_user)) -> User:
    result = db_ops.get_veteran(user_id=current_user.id)

    veteran_data = {
        "id": result["Id"],
        "first_name": result["FirstName"],
        "last_name": result["LastName"],
        "email": result["Email"],
        "username": result["Username"]
    }

    return veteran_data

@app.get("/feed") # Works
def get_feed(current_user: TokenUser = Depends(db_ops.get_user)):    
    results = db_ops.get_all_events()
    return {"data": results, "user": current_user}

@app.get("/events") # Works
def get_events(current_user: TokenUser = Depends(db_ops.get_user)):
    results = db_ops.get_veteran_events(user_id=current_user.id)
    return {"data": results, "user": current_user}

@app.get("/graph")
def get_graph(current_user: TokenUser = Depends(db_ops.get_user)):
    return db_ops.get_graph_data()

@app.get("/graph/network/{veteran_id}")
def get_co_veteran_network(veteran_id: int, current_user: TokenUser = Depends(db_ops.get_user)):
    return db_ops.get_co_veteran_network(veteran_id=veteran_id)

@app.get("/graph/hindex")
def get_hindex_veterans(current_user: TokenUser = Depends(db_ops.get_user)):
    return db_ops.get_high_hindex_veterans()

@app.get("/graph/q1-network")
def get_q1_network(current_user: TokenUser = Depends(db_ops.get_user)):
    return db_ops.get_q1_influence_network()


# Post endpoints
@app.post("/register") # Works
def register(request: RegisterRequest):
    if not request.first_name or not request.last_name or not request.username or not request.password or not request.email:
        raise HTTPException(status_code=400, detail="All fields are required")
    
    hashed_password = auth.hash_password(request.password)
    
    token = db_ops.create_user(
        request.username, 
        hashed_password, 
        request.first_name, 
        request.last_name, 
        request.email
    )
    return {"access_token": token, "token_type": "bearer"}

@app.post("/login") # Works
def login(form: LoginRequest):
    if not form.username or not form.password:
        raise HTTPException(status_code=400, detail="Username and password are required")
    
    user = db_ops.get_user_by_username(form.username)

    if not auth.verify_password(form.password, user["Password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    id = user["Id"]
    token = auth.create_token({"id": id})
    return {"access_token": token, "token_type": "bearer"}

@app.post("/services") # Works
def create_service(service: MilitaryService, current_user: TokenUser = Depends(db_ops.get_user)):
    service = db_ops.create_military_service(
        user_id=current_user.id,
        branch=service.branch,
        year_start=service.year_start,
        year_end=service.year_end
    )
    return service

@app.post("/events") # TEST
def create_event(event: Event, current_user: TokenUser = Depends(db_ops.get_user)):
    results = db_ops.create_event(
        user_id=current_user.id,
        branch=event.branch,
        title=event.title,
        created_date=event.created_date,
        event_date=event.event_date
    )
    
    return {"data": "Event created", "event": results, "user": current_user}

@app.post("/events/{id}") # Works
def join_event(id: int = 0, current_user: TokenUser = Depends(db_ops.get_user)):
    result = db_ops.join_event(user_id=current_user.id, event_id=id)
    return {"data": result, "user": current_user}

@app.post("/accounts") # TEST
def deactivate_account(current_user: TokenUser = Depends(db_ops.get_user)):
    deactivate = db_ops.deactivate_user(user_id=current_user.id)
    return {"data": deactivate, "user": current_user}


# Delete endpoints
@app.delete("/services/{id}") # Works
def delete_service(id: int = 0, current_user: TokenUser = Depends(db_ops.get_user)):
    services = db_ops.get_veteran_services(user_id=current_user.id)
    
    if id not in [service["Id"] for service in services]:
        raise HTTPException(status_code=404, detail="No services found for user")
    
    deleted_service = db_ops.delete_military_service(service_id=id, veteran_id=current_user.id)
    return deleted_service

@app.delete("/events/{id}") # TEST
def delete_event(id: int = 0, current_user: TokenUser = Depends(db_ops.get_user)):
    events = db_ops.get_veteran_events(user_id=current_user.id)
    organizer_ids = [e["EventId"] for e in events if e.get("IsOrganizer")]

    if id not in organizer_ids:
        raise HTTPException(status_code=403, detail="You are not the organizer of this event")

    delete_result = db_ops.delete_event(event_id=id)
    return {"data": delete_result, "user": current_user}

@app.delete("/events/{id}/leave") # TEST
def leave_event(id: int = 0, current_user: TokenUser = Depends(db_ops.get_user)):
    leave_event = db_ops.delete_veteran_from_event(veteran_id=current_user.id, event_id=id)
    return {"data": leave_event, "user": current_user}
