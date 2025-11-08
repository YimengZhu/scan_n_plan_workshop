import { useEffect, useRef, useState } from 'react';

export function useWebSocket(url) {
  const [ws, setWs] = useState(null);
  const reconnectTimeoutRef = useRef(null);
  const reconnectAttempts = useRef(0);
  const maxReconnectAttempts = 5;

  useEffect(() => {
    let socket = null;
    let isMounted = true;
    let connectTimeout = null;

    const connect = () => {
      // Don't connect if already connected or connecting
      if (socket) {
        const readyState = socket.readyState;
        if (readyState === WebSocket.CONNECTING || readyState === WebSocket.OPEN) {
          console.log('WebSocket already connecting or connected, skipping...');
          return;
        }
        // Close the old socket if it's in a bad state
        if (readyState === WebSocket.CLOSING || readyState === WebSocket.CLOSED) {
          try {
            socket.close();
          } catch (e) {
            // Ignore errors
          }
          socket = null;
        }
      }

      try {
        console.log(`Attempting to connect to WebSocket: ${url}`);
        socket = new WebSocket(url);
        
        socket.onopen = () => {
          console.log('WebSocket connected successfully');
          reconnectAttempts.current = 0;
          if (isMounted) {
            setWs(socket);
          }
        };

        socket.onerror = (error) => {
          console.error('WebSocket error:', error);
          console.error('WebSocket URL:', url);
          if (socket) {
            console.error('WebSocket readyState:', socket.readyState);
          }
        };

        socket.onclose = (event) => {
          console.log('WebSocket disconnected', {
            code: event.code,
            reason: event.reason || 'No reason provided',
            wasClean: event.wasClean
          });
          
          if (isMounted) {
            setWs(null);
          }

          // Only attempt to reconnect if component is still mounted and it wasn't a clean close
          if (isMounted && !event.wasClean && reconnectAttempts.current < maxReconnectAttempts) {
            reconnectAttempts.current += 1;
            const delay = Math.min(1000 * Math.pow(2, reconnectAttempts.current), 30000);
            console.log(`Attempting to reconnect in ${delay}ms (attempt ${reconnectAttempts.current}/${maxReconnectAttempts})`);
            reconnectTimeoutRef.current = setTimeout(() => {
              if (isMounted) {
                connect();
              }
            }, delay);
          } else if (reconnectAttempts.current >= maxReconnectAttempts) {
            console.error('Max reconnection attempts reached. WebSocket will not reconnect.');
          }
        };
      } catch (error) {
        console.error('Failed to create WebSocket:', error);
        // Retry after a delay
        if (isMounted && reconnectAttempts.current < maxReconnectAttempts) {
          reconnectAttempts.current += 1;
          const delay = Math.min(1000 * Math.pow(2, reconnectAttempts.current), 30000);
          reconnectTimeoutRef.current = setTimeout(() => {
            if (isMounted) {
              connect();
            }
          }, delay);
        }
      }
    };

    // Wait a bit before connecting to ensure the page is fully loaded
    connectTimeout = setTimeout(() => {
      if (isMounted) {
        connect();
      }
    }, 500);

    return () => {
      isMounted = false;
      if (connectTimeout) {
        clearTimeout(connectTimeout);
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (socket) {
        try {
          socket.close();
        } catch (e) {
          // Ignore errors when closing
        }
      }
    };
  }, [url]);

  return ws;
}

