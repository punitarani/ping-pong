import { useEffect, useRef, useState } from 'react';
import './App.css';

function App() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const [gameState, setGameState] = useState<any>(null);
  const [playerNumber, setPlayerNumber] = useState<number | string | null>(null);
  const [connected, setConnected] = useState(false);
  const keysPressed = useRef<Set<string>>(new Set());
  
  // Use refs to store current state for game loop access
  const gameStateRef = useRef<any>(null);
  const playerNumberRef = useRef<number | string | null>(null);
  
  // Update refs whenever state changes
  useEffect(() => {
    gameStateRef.current = gameState;
  }, [gameState]);
  
  useEffect(() => {
    playerNumberRef.current = playerNumber;
  }, [playerNumber]);

  // WebSocket connection setup - runs only once
  useEffect(() => {
    // Connect to WebSocket
    const ws = new WebSocket('ws://localhost:8000/ws');
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('Connected to server');
      setConnected(true);
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'gameState') {
        setGameState(data.state);
      } else if (data.type === 'playerAssignment') {
        setPlayerNumber(data.player);
      }
    };

    ws.onclose = () => {
      console.log('Disconnected from server');
      setConnected(false);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setConnected(false);
    };

    return () => {
      if (ws) {
        ws.close();
      }
    };
  }, []); // Empty dependency array - only run once

  // Keyboard controls setup - runs only once
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      keysPressed.current.add(e.key.toLowerCase());
    };

    const handleKeyUp = (e: KeyboardEvent) => {
      keysPressed.current.delete(e.key.toLowerCase());
    };

    window.addEventListener('keydown', handleKeyDown);
    window.addEventListener('keyup', handleKeyUp);

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('keyup', handleKeyUp);
    };
  }, []);

  // Game loop - runs only once
  useEffect(() => {
    const gameLoop = () => {
      const ws = wsRef.current;
      if (!ws || ws.readyState !== WebSocket.OPEN) {
        requestAnimationFrame(gameLoop);
        return;
      }
      
      // Get current game state and player number from refs to avoid stale closure
      const currentGameState = gameStateRef.current;
      const currentPlayerNumber = playerNumberRef.current;
      
      if (!currentGameState || typeof currentPlayerNumber !== 'number') {
        requestAnimationFrame(gameLoop);
        return;
      }
      
      const paddle = currentPlayerNumber === 1 ? currentGameState.paddle1 : currentGameState.paddle2;
      let newX = paddle.x;
      let newY = paddle.y;
      const moveSpeed = 8;
      
      // Calculate movement zones
      let moveZoneLeft, moveZoneRight;
      if (currentPlayerNumber === 1) {
        moveZoneLeft = currentGameState.moveZoneMargin;
        moveZoneRight = moveZoneLeft + currentGameState.moveZoneWidth;
      } else {
        moveZoneRight = currentGameState.width - currentGameState.moveZoneMargin;
        moveZoneLeft = moveZoneRight - currentGameState.moveZoneWidth;
      }
      
      // Both players use WASD
      if (currentPlayerNumber === 1 || currentPlayerNumber === 2) {
        // Vertical movement: W/S
        if (keysPressed.current.has('w')) {
          newY = Math.max(0, paddle.y - moveSpeed);
        }
        if (keysPressed.current.has('s')) {
          newY = Math.min(currentGameState.height - currentGameState.paddleHeight, paddle.y + moveSpeed);
        }
        
        // Horizontal movement: A/D (within movement zone)
        if (keysPressed.current.has('a')) {
          newX = Math.max(moveZoneLeft, paddle.x - moveSpeed);
        }
        if (keysPressed.current.has('d')) {
          newX = Math.min(moveZoneRight - currentGameState.paddleWidth, paddle.x + moveSpeed);
        }
      }
      
      if (newX !== paddle.x || newY !== paddle.y) {
        ws.send(JSON.stringify({
          type: 'paddleMove',
          x: newX,
          y: newY
        }));
      }
      
      requestAnimationFrame(gameLoop);
    };
    
    gameLoop();
    
    // No cleanup needed since gameLoop handles its own recursion
  }, []);

  // Draw game
  useEffect(() => {
    if (!gameState || !canvasRef.current) return;
    
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    // Clear canvas
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, gameState.width, gameState.height);
    
    // Draw movement zones (gray boxes)
    ctx.fillStyle = '#333';
    // Player 1 movement zone (left side)
    const p1ZoneLeft = gameState.moveZoneMargin;
    const p1ZoneWidth = gameState.moveZoneWidth;
    ctx.fillRect(p1ZoneLeft, 0, p1ZoneWidth, gameState.height);
    
    // Player 2 movement zone (right side) 
    const p2ZoneRight = gameState.width - gameState.moveZoneMargin;
    const p2ZoneLeft = p2ZoneRight - gameState.moveZoneWidth;
    ctx.fillRect(p2ZoneLeft, 0, gameState.moveZoneWidth, gameState.height);
    
    // Create 2 square collision boxes
    ctx.fillStyle = '#ddd';
    ctx.fillRect(gameState.sq1.x, gameState.sq1.y, gameState.squareWidth, gameState.squareWidth);
    ctx.fillRect(gameState.sq2.x, gameState.sq2.y, gameState.squareWidth, gameState.squareWidth);
    

    // Draw paddles
    ctx.fillStyle = '#fff';
    // Paddle 1
    ctx.fillRect(gameState.paddle1.x, gameState.paddle1.y, gameState.paddleWidth, gameState.paddleHeight);
    // Paddle 2
    ctx.fillRect(gameState.paddle2.x, gameState.paddle2.y, gameState.paddleWidth, gameState.paddleHeight);
    
    // Draw ball
    ctx.beginPath();
    ctx.arc(gameState.ball.x, gameState.ball.y, gameState.ballRadius, 0, Math.PI * 2);
    ctx.fill();
    
    // Draw center line
    ctx.strokeStyle = '#fff';
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    ctx.moveTo(gameState.width / 2, 0);
    ctx.lineTo(gameState.width / 2, gameState.height);
    ctx.stroke();
    ctx.setLineDash([]);
    
    // Draw scores
    ctx.font = '48px Arial';
    ctx.fillText(gameState.paddle1.score.toString(), gameState.width / 2 - 100, 50);
    ctx.fillText(gameState.paddle2.score.toString(), gameState.width / 2 + 70, 50);
    
  }, [gameState]);

  return (
    <div style={{ 
      display: 'flex', 
      flexDirection: 'column', 
      alignItems: 'center', 
      padding: '20px', 
      backgroundColor: '#222', 
      minHeight: '100vh',
      color: '#fff'
    }}>
      <h1>Ping Pong Game</h1>
      
      <div style={{ marginBottom: '10px' }}>
        Status: {connected ? '🟢 Connected' : '🔴 Disconnected'} | 
        Player: {playerNumber === 'spectator' ? 'Spectator' : playerNumber ? `Player ${playerNumber}` : 'Waiting...'}
      </div>
      
      <div style={{ marginBottom: '20px' }}>
        {(playerNumber === 1 || playerNumber === 2) && "Use WASD keys to move (W/S = up/down, A/D = left/right within gray zone)"}
        {playerNumber === 'spectator' && "Spectating - Game is full"}
        {!playerNumber && "Waiting for player assignment..."}
      </div>
      
      <canvas 
        ref={canvasRef} 
        width={800} 
        height={600}
        style={{ border: '2px solid #fff' }}
      />
    </div>
  );
}

export default App
