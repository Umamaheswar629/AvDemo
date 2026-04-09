import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { AvStore } from '../store/av.store';

interface AnalyzeRequest {
  room: string;
  issue: string;
}

interface AnalyzeResponse {
  logs: string[];
  final_status: string;
  room: string;
  issue: string;
  steps_taken: number;
}

@Injectable({
  providedIn: 'root'
})
export class AvMonitorService {
  private http = inject(HttpClient);
  private store = inject(AvStore);
  private backendUrl = 'http://localhost:8000/analyze_issue';

  // We can track if simulation is currently happening
  isSimulating = false;

  triggerRandomIssue() {
    if (this.isSimulating) return;
    this.isSimulating = true;

    // 1. Pick a random room that is currently online
    const onlineRooms = this.store.rooms().filter(r => r.status === 'online');
    if (onlineRooms.length === 0) {
      this.isSimulating = false;
      return;
    }
    
    const randomIdx = Math.floor(Math.random() * onlineRooms.length);
    const targetRoom = onlineRooms[randomIdx];

    const issueDescriptions = [
      'HDMI cable disconnected',
      'Display not turning on',
      'Microphone mute stuck',
      'Camera offline',
      'Audio distortion detected'
    ];
    const randomIssue = issueDescriptions[Math.floor(Math.random() * issueDescriptions.length)];

    // 2. Set the room to offline and log it
    this.store.clearLogs();
    this.store.addLog(`[SYSTEM] Auto-detection: Issue spotted in ${targetRoom.name}`);
    this.store.addLog(`[SYSTEM] Dispatching to Agentic AI...`);
    this.store.updateRoomStatus(targetRoom.id, 'offline');

    // Add a slight delay before calling the AI so the user can see the offline state
    setTimeout(() => {
      this.store.updateRoomStatus(targetRoom.id, 'diagnosing');
      this.analyzeIssue(targetRoom.id, randomIssue);
    }, 1500);
  }

  private analyzeIssue(roomId: string, issueStr: string) {
    const payload: AnalyzeRequest = { room: roomId, issue: issueStr };

    this.http.post<AnalyzeResponse>(this.backendUrl, payload).subscribe({
      next: (response) => {
        // Stream logs back into the UI one by one with a tiny delay for visual effect
        let delay = 0;
        response.logs.forEach(logLine => {
          setTimeout(() => {
            this.store.addLog(logLine);
          }, delay);
          delay += 600; // staggered output simulates real-time typing
        });

        // After all logs have printed, update the final status
        setTimeout(() => {
          if (response.final_status === 'resolved') {
            this.store.updateRoomStatus(roomId, 'online');
          } else {
            this.store.updateRoomStatus(roomId, 'offline'); // Could not fix
            this.store.addLog(`[SYSTEM] Escalating ticket to human team.`);
          }
          this.isSimulating = false;
        }, delay + 500);
      },
      error: (err) => {
        this.store.addLog(`[ERROR] Backend connection failed: ${err.message}`);
        this.store.updateRoomStatus(roomId, 'offline');
        this.isSimulating = false;
      }
    });
  }
}
