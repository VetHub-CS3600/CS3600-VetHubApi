from typing import List
from database import get_db
from fastapi import HTTPException
from auth import create_token, verify_password, get_user, hash_password
from Models.User import User

# Database operations for the VetHub API

def execute_query(query, params=None, fetch=False):
    """
    Description:
        Executes a given SQL query with optional parameters and returns the result.
    Args:
        query (str): The SQL query to execute.
        params (tuple, optional): A tuple of parameters to pass to the SQL query. Defaults to None.
        fetch (bool, optional): Whether to fetch and return results from the query. Defaults to False.
    Returns:
        list or int: If fetch is True, returns a list of dictionaries representing the query results. If fetch is False, returns the number of affected rows.
    Raises:
        HTTPException: If the database connection fails or if there is an error during query execution.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection failed")
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(query, params)
        result = cursor.fetchall() if fetch else cursor.rowcount
        db.commit()
        return result
    except Exception as e:
        db.rollback()
        raise e
    finally:
        cursor.close()
        db.close()

# Get functions
def get_user_by_username(username: str):
    """
    Description:
        Fetches a user's information from the database based on their username.
    Args:
        username (str): The username of the user to fetch.
    Returns:
        dict: A dictionary containing the user's information, including their ID, first name, last name, email, username, and password.
    """    
    
    results = execute_query(
        """
            SELECT * 
            FROM vethub.Veterans
            WHERE Username = %s;
        """,
        (username,), 
        fetch=True
    )
    
    if not results:
        raise HTTPException(status_code=404, detail="User not found")
    
    return results[0]

def get_veteran_services(user_id: int):
    """
    Description:
        Fetches the military service records for a given veteran.
    Args:
        user_id (int): The ID of the veteran whose service records are to be fetched.
    Returns:
        List[dict]: A list of dictionaries, each containing the branch, year start, and year end of a military service record.
    """
    
    results = execute_query(
        """
            SELECT 
                MilitaryServices.Id,
                MilitaryServices.Branch, 
                MilitaryServices.YearStart, 
                MilitaryServices.YearEnd
            FROM vethub.Veterans AS Veterans
            INNER JOIN vethub.MilitaryServices AS MilitaryServices ON Veterans.Id = MilitaryServices.VeteranId
            WHERE Veterans.Id = %s;
        """,
        (user_id,),
        fetch=True
    )
    
    if not results:
        raise HTTPException(status_code=404, detail="No military services found for this veteran")
    
    return results

def get_veteran_events(user_id: int):
    """
    Description:
        Fetches the events associated with a given veteran.
    Args:
        user_id (int): The ID of the veteran whose events are to be fetched.
    Returns:
        List[dict]: A list of dictionaries, each containing the details of an event associated with the veteran.
    """
    
    results = execute_query(
        """
            SELECT 
                Events.*,
                OrganizerVet.Id AS OrganizerId,
                CONCAT(OrganizerVet.FirstName, ' ', OrganizerVet.LastName) AS CreatedBy,
                AttendeeCount.Total AS AttendeeCount
            FROM vethub.VeteranEvents AS VeteranEvents
                INNER JOIN vethub.Events AS Events 
                    ON VeteranEvents.EventId = Events.Id
                LEFT JOIN vethub.VeteranEvents AS OrganizerVE 
                    ON OrganizerVE.EventId = Events.Id 
                    AND OrganizerVE.IsOrganizer = TRUE
                LEFT JOIN vethub.Veterans AS OrganizerVet 
                    ON OrganizerVet.Id = OrganizerVE.VeteranId
                LEFT JOIN (
                    SELECT EventId, COUNT(*) AS Total
                    FROM vethub.VeteranEvents
                    GROUP BY EventId
                ) AS AttendeeCount 
                    ON AttendeeCount.EventId = Events.Id
            WHERE VeteranEvents.VeteranId = %s
            ORDER BY Events.EventDate DESC;
        """,
        (user_id,),
        fetch=True
    )
    
    if not results:
        raise HTTPException(status_code=404, detail="No events found for this veteran")
    
    return results

def get_veteran(user_id: int):
    """
    Description:
        Fetches the veteran's information based on their user ID.
    Args:
        user_id (int): The ID of the veteran to fetch.
    Returns:
        User: A User object containing the veteran's information.
    """
    
    results: List[User] = execute_query(
        """
            SELECT 
                Id,
                FirstName,
                LastName,
                Email,
                Username
            FROM vethub.Veterans AS Veterans
            WHERE Veterans.Id = %s;
        """, 
        (user_id,),
        fetch=True
    )
    
    if not results:
        raise HTTPException(status_code=404, detail="Veteran not found")
    
    return results[0]

def get_all_events():
    """
    Description:
        Fetches the most recent events from the database.
    Returns:
        List[dict]: A list of dictionaries, each containing the details of an event.
    """

    results = execute_query(
        """
            SELECT 
                Events.Id As Id,
                Events.Branch AS Branch,
                Events.Title AS Title,
                Events.CreatedDate AS CreatedDate,
                Events.EventDate AS EventDate,
                CONCAT(Veterans.FirstName, ' ', Veterans.LastName) AS CreatedBy,
                AttendeeCount.Total AS AttendeeCount
            FROM vethub.Events AS Events
            INNER JOIN vethub.VeteranEvents AS VeteranEvents ON Events.Id = VeteranEvents.EventId
            INNER JOIN vethub.Veterans AS Veterans ON VeteranEvents.VeteranId = Veterans.Id
            INNER JOIN (
                    SELECT EventId, COUNT(*) AS Total
                    FROM vethub.VeteranEvents
                    GROUP BY EventId
                ) AS AttendeeCount 
                    ON AttendeeCount.EventId = Events.Id
            AND VeteranEvents.IsOrganizer = TRUE
            ORDER BY Events.EventDate DESC
            LIMIT %s;
        """,
        (30,), 
        fetch=True
    )
    
    if not results:
        raise HTTPException(status_code=404, detail="No events found")  
    
    return results

def get_graph_data():
    """
    Fetches all data needed to build the Cytoscape graph.
    Returns nodes (veterans + events) and edges (attendance/hosting relationships).
    """
    veterans = execute_query(
        """
            SELECT Id, FirstName, LastName, Username
            FROM vethub.Veterans;
        """,
        fetch=True
    )

    events = execute_query(
        """
            SELECT Id, Title, Branch, EventDate, AttendeeCount.Total AS AttendeeCount
            FROM vethub.Events
            LEFT JOIN (
                SELECT EventId, COUNT(*) AS Total
                FROM vethub.VeteranEvents
                GROUP BY EventId
            ) AS AttendeeCount ON AttendeeCount.EventId = Events.Id;
        """,
        fetch=True
    )

    relationships = execute_query(
        """
            SELECT VeteranId, EventId, IsOrganizer
            FROM vethub.VeteranEvents;
        """,
        fetch=True
    )

    nodes = [
        *[{ "data": {
            "id":    f"user_{v['Id']}",
            "label": f"{v['FirstName']} {v['LastName']}",
            "type":  "user",
            "username": v["Username"],
        }} for v in veterans],

        *[{ "data": {
            "id":        f"event_{e['Id']}",
            "label":     e["Title"],
            "type":      "event",
            "branch":    e["Branch"],
            "date":      str(e["EventDate"]),
            "attendees": e["AttendeeCount"],
        }} for e in events],
    ]

    edges = [
        { "data": {
            "id":     f"rel_{r['VeteranId']}_{r['EventId']}",
            "source": f"user_{r['VeteranId']}",
            "target": f"event_{r['EventId']}",
            "label":  "hosts" if r["IsOrganizer"] else "attends",
        }} for r in relationships
    ]

    return { "nodes": nodes, "edges": edges }

def get_co_veteran_network(veteran_id: int):
    """
    Description:
        Builds a Cytoscape-compatible subgraph of veterans connected to the given veteran
        through shared event attendance.
    Args:
        veteran_id (int): The ID of the target veteran.
    Returns:
        dict: A dictionary with 'nodes' and 'edges' lists for Cytoscape rendering.
    """
    shared_events = execute_query(
        """
            SELECT DISTINCT e.Id, e.Title, e.Branch, e.EventDate
            FROM vethub.Events e
            INNER JOIN vethub.VeteranEvents ve ON e.Id = ve.EventId
            WHERE ve.VeteranId = %s;
        """,
        (veteran_id,),
        fetch=True
    )

    if not shared_events:
        raise HTTPException(status_code=404, detail="No events found for this veteran")

    event_ids = [e["Id"] for e in shared_events]
    placeholders = ",".join(["%s"] * len(event_ids))

    co_veterans = execute_query(
        f"""
            SELECT DISTINCT v.Id, v.FirstName, v.LastName, v.Username
            FROM vethub.Veterans v
            INNER JOIN vethub.VeteranEvents ve ON v.Id = ve.VeteranId
            WHERE ve.EventId IN ({placeholders});
        """,
        tuple(event_ids),
        fetch=True
    )

    relationships = execute_query(
        f"""
            SELECT VeteranId, EventId, IsOrganizer
            FROM vethub.VeteranEvents
            WHERE EventId IN ({placeholders});
        """,
        tuple(event_ids),
        fetch=True
    )

    nodes = [
        *[{"data": {
            "id":       f"user_{v['Id']}",
            "label":    f"{v['FirstName']} {v['LastName']}",
            "type":     "user",
            "username": v["Username"],
        }} for v in co_veterans],
        *[{"data": {
            "id":     f"event_{e['Id']}",
            "label":  e["Title"],
            "type":   "event",
            "branch": e["Branch"],
            "date":   str(e["EventDate"]),
        }} for e in shared_events],
    ]

    edges = [{"data": {
        "id":     f"rel_{r['VeteranId']}_{r['EventId']}",
        "source": f"user_{r['VeteranId']}",
        "target": f"event_{r['EventId']}",
        "label":  "hosts" if r["IsOrganizer"] else "attends",
    }} for r in relationships]

    return {"nodes": nodes, "edges": edges}

def get_high_hindex_veterans():
    """
    Description:
        Returns veterans whose h-index (largest h such that they attended at least h events
        each with at least h attendees) is >= 5, computed via SQL window functions.
    Returns:
        dict: A dictionary with 'nodes' (veteran nodes annotated with h_index) and empty 'edges'.
    """
    results = execute_query(
        """
            WITH EventAttendance AS (
                SELECT
                    ve.VeteranId,
                    ve.EventId,
                    COUNT(*) OVER (PARTITION BY ve.EventId) AS EventAttendeeCount
                FROM vethub.VeteranEvents ve
            ),
            RankedEvents AS (
                SELECT
                    VeteranId,
                    EventId,
                    EventAttendeeCount,
                    RANK() OVER (PARTITION BY VeteranId ORDER BY EventAttendeeCount DESC) AS EventRank
                FROM EventAttendance
            ),
            HIndex AS (
                SELECT
                    VeteranId,
                    MAX(CASE WHEN EventAttendeeCount >= EventRank THEN EventRank ELSE 0 END) AS h_index
                FROM RankedEvents
                GROUP BY VeteranId
            )
            SELECT v.Id, v.FirstName, v.LastName, v.Username, hi.h_index
            FROM HIndex hi
            INNER JOIN vethub.Veterans v ON v.Id = hi.VeteranId
            WHERE hi.h_index >= 5
            ORDER BY hi.h_index DESC;
        """,
        fetch=True
    )

    if not results:
        raise HTTPException(status_code=404, detail="No veterans with h-index >= 5 found")

    nodes = [{"data": {
        "id":       f"user_{r['Id']}",
        "label":    f"{r['FirstName']} {r['LastName']}",
        "type":     "user",
        "username": r["Username"],
        "h_index":  r["h_index"],
    }} for r in results]

    return {"nodes": nodes, "edges": []}

def get_q1_influence_network():
    """
    Description:
        Builds a Cytoscape-compatible graph of the top-quartile (Q1) events by attendance
        and all veterans connected to them, using NTILE(4) to identify Q1 events.
    Returns:
        dict: A dictionary with 'nodes' and 'edges' lists for Cytoscape rendering.
    """
    top_events = execute_query(
        """
            WITH EventQuartiles AS (
                SELECT
                    EventId,
                    COUNT(*) AS AttendeeCount,
                    NTILE(4) OVER (ORDER BY COUNT(*) DESC) AS Quartile
                FROM vethub.VeteranEvents
                GROUP BY EventId
            )
            SELECT e.Id, e.Title, e.Branch, e.EventDate, eq.AttendeeCount
            FROM EventQuartiles eq
            INNER JOIN vethub.Events e ON e.Id = eq.EventId
            WHERE eq.Quartile = 1;
        """,
        fetch=True
    )

    if not top_events:
        raise HTTPException(status_code=404, detail="No Q1 influence events found")

    event_ids = [e["Id"] for e in top_events]
    placeholders = ",".join(["%s"] * len(event_ids))

    veterans = execute_query(
        f"""
            SELECT DISTINCT v.Id, v.FirstName, v.LastName, v.Username
            FROM vethub.Veterans v
            INNER JOIN vethub.VeteranEvents ve ON v.Id = ve.VeteranId
            WHERE ve.EventId IN ({placeholders});
        """,
        tuple(event_ids),
        fetch=True
    )

    relationships = execute_query(
        f"""
            SELECT VeteranId, EventId, IsOrganizer
            FROM vethub.VeteranEvents
            WHERE EventId IN ({placeholders});
        """,
        tuple(event_ids),
        fetch=True
    )

    nodes = [
        *[{"data": {
            "id":       f"user_{v['Id']}",
            "label":    f"{v['FirstName']} {v['LastName']}",
            "type":     "user",
            "username": v["Username"],
        }} for v in veterans],
        *[{"data": {
            "id":       f"event_{e['Id']}",
            "label":    e["Title"],
            "type":     "event",
            "branch":   e["Branch"],
            "date":     str(e["EventDate"]),
            "attendees": e["AttendeeCount"],
        }} for e in top_events],
    ]

    edges = [{"data": {
        "id":     f"rel_{r['VeteranId']}_{r['EventId']}",
        "source": f"user_{r['VeteranId']}",
        "target": f"event_{r['EventId']}",
        "label":  "hosts" if r["IsOrganizer"] else "attends",
    }} for r in relationships]

    return {"nodes": nodes, "edges": edges}

def event_exists(event_id: int):
    """
    Description:
        Checks if an event with the given ID exists in the database.
    Args:
        event_id (int): The ID of the event to check for existence.
    Returns:
        bool: True if the event exists, False otherwise.
    """
    
    results = execute_query(
        """
            SELECT Id 
            FROM vethub.Events
            WHERE Id = %s;
        """,
        (event_id,),
        fetch=True
    )
    
    if not results:
        return False
    
    return True

def service_exists(service_id: int, veteran_id: int):
    """
    Description:
        Checks if a military service record with the given ID exists for the specified veteran.
    Args:
        service_id (int): The ID of the military service record to check for existence.
        veteran_id (int): The ID of the veteran to whom the service record belongs.
    Returns:
        bool: True if the service record exists, False otherwise.
    """
    
    results = execute_query(
        """
            SELECT Id 
            FROM vethub.MilitaryServices
            WHERE Id = %s AND VeteranId = %s;
        """,
        (service_id, veteran_id),
        fetch=True
    )
    
    if not results:
        return False

    return True

# Create functions
def create_user(username: str, password: str, first_name: str, last_name: str, email: str):
    """
    Description:
        Creates a new user in the database and returns an authentication token for that user.
    Args:
        username (str): The desired username for the new user.
        password (str): The desired password for the new user (should be hashed before calling this function).
        first_name (str): The first name of the new user.
        last_name (str): The last name of the new user.
        email (str): The email address of the new user.
    Returns:
        str: An authentication token for the newly created user.
    """
    
    results = execute_query(
        """
            INSERT INTO vethub.Veterans (FirstName, LastName, Email, IsActive, Username, Password)
            VALUES (%s, %s, %s, %s, %s, %s);
        """,
        (first_name, last_name, email, True, username, password)
    )
    
    if not results:
        raise HTTPException(status_code=400, detail="Failed to create user")
    
    # Fetch the newly created user to get their ID
    user = get_user_by_username(username=username)
    id = user["Id"]

    token = create_token({"id": id})
    return token

def deactivate_user(user_id: int):
    """
    Description:
        Deactivates a user's account by setting their IsActive status to False.
    Args:
        user_id (int): The ID of the user to deactivate.
    Returns:
        dict: A message indicating the result of the deactivation operation.
    """
    
    results = execute_query(
        """
            UPDATE vethub.Veterans
            SET IsActive = %s
            WHERE Id = %s;
        """,
        (False, user_id)
    )
    
    if not results:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "Account deactivated successfully"}

def create_military_service(user_id: int, branch: str, year_start: int, year_end: int):
    """
    Description:
        Creates a new military service record for a given veteran.
    Args:
        user_id (int): The ID of the veteran to whom the service record will be associatedd.
        branch (str): The branch of the military in which the veteran served.
        year_start (int): The year the veteran started their service.
        year_end (int): The year the veteran ended their service.
    Returns:
        dict: A message indicating the result of the creation operation.
    """

    results = execute_query(
        """
            INSERT INTO vethub.MilitaryServices (VeteranId, Branch, YearStart, YearEnd)
            VALUES (%s, %s, %s, %s);
        """,
        (user_id, branch, year_start, year_end)
    )
    
    if not results:
        raise HTTPException(status_code=400, detail="Failed to create service")
    
    return {"message": "Service created successfully"}

def create_event(user_id, branch, title, created_date, event_date):
    """
    Description:
        Creates a new event in the database and associates the creating user as the organizer of the event.
    Args:
        branch (str): The branch of the military associated with the event.
        title (str): The title of the event.
        created_date (str): The date the event was created.
        event_date (str): The date the event is scheduled to occur.
    Returns:
        dict: A message indicating the result of the creation operation.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection failed")

    cursor = db.cursor(dictionary=True)
    try:
        # Insert the new event
        cursor.execute(
            """
                INSERT INTO vethub.Events (Branch, Title, CreatedDate, EventDate)
                VALUES (%s, %s, %s, %s);
            """,
            (branch, title, created_date, event_date)
        )

        event_id = cursor.lastrowid

        if not event_id:
            raise HTTPException(status_code=400, detail="Failed to create event")

        # Associate the user as the organizer of the event
        cursor.execute(
            """
                INSERT INTO vethub.VeteranEvents (VeteranId, EventId, IsOrganizer)
                VALUES (%s, %s, %s);
            """,
            (user_id, event_id, True)
        )

        db.commit()
    except Exception as e:
        db.rollback()
        raise e
    finally:
        cursor.close()
        db.close()

    return {"message": "Event created successfully"}

def join_event(user_id: int, event_id: int):
    """
    Description:
        Adds a veteran to an event as a participant.
    Args:
        user_id (int): The ID of the veteran who wants to join the event.
        event_id (int): The ID of the event the veteran wants to join.
    Returns:
        dict: A message indicating the result of the join operation.
    """
    if not event_exists(event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    
    results = execute_query(
        """
            INSERT INTO vethub.VeteranEvents (VeteranId, EventId, IsOrganizer)
            VALUES (%s, %s, %s);
        """,
        (user_id, event_id, False)
    )
    
    if not results:
        raise HTTPException(status_code=400, detail="Failed to join event")
    
    return {"message": "Joined event successfully"}

# Delete functions
def delete_military_service(service_id: int, veteran_id: int):
    """
    Description:
        Deletes a military service record for a given veteran.
    Args:
        service_id (int): The ID of the military service record to delete.
        veteran_id (int): The ID of the veteran to whom the service record belongs.
    Returns:
        dict: A message indicating the result of the deletion operation.
    """

    if not service_exists(service_id, veteran_id):
        raise HTTPException(status_code=404, detail="Service not found")
    
    results = execute_query(
        """
            DELETE FROM vethub.MilitaryServices
            WHERE Id = %s AND VeteranId = %s;
        """,
        (service_id, veteran_id)
    )

    if not results:
        raise HTTPException(status_code=404, detail="Service not found")
    
    return {"message": "Service deleted successfully"}

def delete_event(event_id: int):
    """
    Description:
        Deletes an event from the database.
    Args:
        event_id (int): The ID of the event to delete.
    Returns:
        dict: A message indicating the result of the deletion operation.
    """
    
    if not event_exists(event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    
    results = execute_query(
        """
            DELETE FROM vethub.Events
            WHERE Id = %s;
        """,
        (event_id,)
    )
    
    if not results:
        raise HTTPException(status_code=404, detail="Event not found")
    
    return {"message": "Event deleted successfully"}

def delete_veteran_from_event(veteran_id: int, event_id: int):
    """
    Description:
        Removes a veteran from an event they are participating in.
    Args:
        veteran_id (int): The ID of the veteran to remove from the event.
        event_id (int): The ID of the event from which to remove the veteran.
    Returns:
        dict: A message indicating the result of the removal operation.
    """
    
    results = execute_query(
        """
            DELETE FROM vethub.VeteranEvents
            WHERE VeteranId = %s AND EventId = %s;
        """,
        (veteran_id, event_id)
    )
    
    if not results:
        raise HTTPException(status_code=404, detail="Veteran not found in event")
    
    return {"message": "Left event successfully"}
