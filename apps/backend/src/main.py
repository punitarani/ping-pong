import random
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import asyncio
import json
from typing import Dict
import os

# Load environment variables
load_dotenv()

app = FastAPI(
    title="Ping Pong Game Backend",
    description="FastAPI backend for Ping Pong Game",
    version="0.1.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
    ],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_random_position():
    excludeX, excludeY = [350, 450], [250, 350]
    rangeX, rangeY = [200, 600], [100, 500]

    x, y = excludeX[0], excludeY[0]
    while x not in range(*excludeX) and y not in range(*excludeY):
        x, y = random.randint(*rangeX), random.randint(*rangeY)
    return {"x": random.randint(*rangeX), "y": random.randint(*rangeY)}


# Game state
game_state = {
    "ball": {"x": 400, "y": 300, "vx": 4, "vy": 3},
    "paddle1": {"x": 50, "y": 250, "score": 0},
    "paddle2": {"x": 740, "y": 250, "score": 0},
    "sq1": get_random_position(),
    "sq2": get_random_position(),
    "width": 800,
    "height": 600,
    "paddleHeight": 100,
    "paddleWidth": 10,
    "squareWidth": 40,
    "ballRadius": 10,
    "moveZoneWidth": 150,  # Width of movement zone for each player
    "moveZoneMargin": 20,  # Margin from edge
}

# Connected clients
clients: Dict[str, WebSocket] = {}
player_assignments = {}  # websocket_id -> player_number


async def game_loop():
    """Main game loop running at ~60 FPS"""
    while True:
        # Update ball position
        ball = game_state["ball"]
        ball["x"] += ball["vx"]
        ball["y"] += ball["vy"]

        # Ball collision with top/bottom walls
        if (
            ball["y"] <= game_state["ballRadius"]
            or ball["y"] >= game_state["height"] - game_state["ballRadius"]
        ):
            ball["vy"] = -ball["vy"]

        # Ball collision with paddles
        paddle_height = game_state["paddleHeight"]
        paddle_width = game_state["paddleWidth"]
        square_width = game_state["squareWidth"]
        ball_radius = game_state["ballRadius"]

        # Left paddle (paddle1) collision
        paddle1_left = game_state["paddle1"]["x"]
        paddle1_right = game_state["paddle1"]["x"] + paddle_width
        paddle1_top = game_state["paddle1"]["y"]
        paddle1_bottom = game_state["paddle1"]["y"] + paddle_height

        if (
            ball["x"] - ball_radius <= paddle1_right
            and ball["x"] + ball_radius >= paddle1_left
            and ball["y"] >= paddle1_top
            and ball["y"] <= paddle1_bottom
            and ball["vx"] < 0  # Only reverse if moving towards paddle
        ):
            ball["vx"] = abs(ball["vx"])  # Make sure it goes right

        # Right paddle (paddle2) collision
        paddle2_left = game_state["paddle2"]["x"]
        paddle2_right = game_state["paddle2"]["x"] + paddle_width
        paddle2_top = game_state["paddle2"]["y"]
        paddle2_bottom = game_state["paddle2"]["y"] + paddle_height

        if (
            ball["x"] + ball_radius >= paddle2_left
            and ball["x"] - ball_radius <= paddle2_right
            and ball["y"] >= paddle2_top
            and ball["y"] <= paddle2_bottom
            and ball["vx"] > 0  # Only reverse if moving towards square
        ):
            ball["vx"] = -abs(ball["vx"])  # Make sure it goes left

        # Handle square 1 collision
        sq1_left = game_state["sq1"]["x"]
        sq1_right = game_state["sq1"]["x"] + square_width
        sq1_top = game_state["sq1"]["y"]
        sq1_bottom = game_state["sq1"]["y"] + square_width

        if (
            ball["x"] + ball_radius >= sq1_left
            and ball["x"] - ball_radius <= sq1_right
            and ball["y"] >= sq1_top
            and ball["y"] <= sq1_bottom
            and ball["vx"] > 0  # Only reverse if moving towards square
        ):
            ball["vx"] = -abs(ball["vx"])  # Make sure it goes left

        # Ball collision with top/bottom square sides of square 1
        if (
            ball["x"] + ball_radius >= sq1_left
            and ball["x"] - ball_radius <= sq1_right
            and ball["y"] <= sq1_top
            and ball["y"] >= sq1_bottom
            and ball["vy"] > 0  # Only reverse if moving towards square
        ):
            ball["vy"] = -ball["vy"]

        # Handle square 2 collision
        sq2_left = game_state["sq2"]["x"]
        sq2_right = game_state["sq2"]["x"] + square_width
        sq2_top = game_state["sq2"]["y"]
        sq2_bottom = game_state["sq2"]["y"] + square_width

        if (
            ball["x"] + ball_radius >= sq2_left
            and ball["x"] - ball_radius <= sq2_right
            and ball["y"] >= sq2_top
            and ball["y"] <= sq2_bottom
            and ball["vx"] > 0  # Only reverse if moving towards paddle
        ):
            ball["vx"] = -abs(ball["vx"])  # Make sure it goes left

        # Ball collision with top/bottom square sides of square 2
        if (
            ball["x"] + ball_radius >= sq2_left
            and ball["x"] - ball_radius <= sq2_right
            and ball["y"] <= sq2_top
            and ball["y"] >= sq2_bottom
            and ball["vy"] > 0  # Only reverse if moving towards square
        ):
            ball["vy"] = -ball["vy"]

        # Score when ball goes out of bounds
        if ball["x"] < 0:
            game_state["paddle2"]["score"] += 1
            ball["x"] = 400
            ball["y"] = 300
            ball["vx"] = 4
            ball["vy"] = 3
        elif ball["x"] > game_state["width"]:
            game_state["paddle1"]["score"] += 1
            ball["x"] = 400
            ball["y"] = 300
            ball["vx"] = -4
            ball["vy"] = 3

        # Broadcast state to all clients
        if clients:
            message = json.dumps({"type": "gameState", "state": game_state})
            disconnected = []
            # Create a copy of the items to avoid RuntimeError during iteration
            clients_copy = list(clients.items())
            for client_id, websocket in clients_copy:
                try:
                    await websocket.send_text(message)
                except:
                    disconnected.append(client_id)

            # Remove disconnected clients
            for client_id in disconnected:
                if client_id in clients:
                    del clients[client_id]
                if client_id in player_assignments:
                    del player_assignments[client_id]

        await asyncio.sleep(1 / 60)  # 60 FPS


@app.on_event("startup")
async def startup_event():
    asyncio.create_task(game_loop())


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    client_id = str(id(websocket))
    clients[client_id] = websocket

    # Assign player number (1 or 2)
    if len(player_assignments) == 0:
        player_assignments[client_id] = 1
        await websocket.send_text(json.dumps({"type": "playerAssignment", "player": 1}))
    elif len(player_assignments) == 1:
        player_assignments[client_id] = 2
        await websocket.send_text(json.dumps({"type": "playerAssignment", "player": 2}))
    else:
        await websocket.send_text(
            json.dumps({"type": "playerAssignment", "player": "spectator"})
        )

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            # Handle paddle movement
            if message["type"] == "paddleMove":
                player = player_assignments.get(client_id)
                if player == 1:
                    # Clamp paddle position within bounds and movement zone
                    move_zone_left = game_state["moveZoneMargin"]
                    move_zone_right = move_zone_left + game_state["moveZoneWidth"]

                    new_x = max(
                        move_zone_left,
                        min(
                            move_zone_right - game_state["paddleWidth"],
                            message.get("x", game_state["paddle1"]["x"]),
                        ),
                    )
                    new_y = max(
                        0,
                        min(
                            game_state["height"] - game_state["paddleHeight"],
                            message.get("y", game_state["paddle1"]["y"]),
                        ),
                    )
                    game_state["paddle1"]["x"] = new_x
                    game_state["paddle1"]["y"] = new_y
                elif player == 2:
                    # Clamp paddle position within bounds and movement zone
                    move_zone_right = game_state["width"] - game_state["moveZoneMargin"]
                    move_zone_left = move_zone_right - game_state["moveZoneWidth"]

                    new_x = max(
                        move_zone_left,
                        min(
                            move_zone_right - game_state["paddleWidth"],
                            message.get("x", game_state["paddle2"]["x"]),
                        ),
                    )
                    new_y = max(
                        0,
                        min(
                            game_state["height"] - game_state["paddleHeight"],
                            message.get("y", game_state["paddle2"]["y"]),
                        ),
                    )
                    game_state["paddle2"]["x"] = new_x
                    game_state["paddle2"]["y"] = new_y

    except WebSocketDisconnect:
        if client_id in clients:
            del clients[client_id]
        if client_id in player_assignments:
            del player_assignments[client_id]


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {"message": "Welcome to Ping Pong Game Backend!"}


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/api/hello")
async def hello() -> dict[str, str]:
    """Hello API endpoint."""
    return {"message": "Hello from Ping Pong Game!"}


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port, reload=True)
