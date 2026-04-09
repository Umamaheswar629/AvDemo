import { Injectable, signal, computed } from '@angular/core';

export interface Room {
  id: string;
  name: string;
  status: 'online' | 'offline' | 'diagnosing';
}

@Injectable({
  providedIn: 'root'
})
export class AvStore {
  // Main signals
  rooms = signal<Room[]>([
    { id: 'Room101', name: 'Boardroom (101)', status: 'online' },
    { id: 'Room102', name: 'Huddle A (102)', status: 'online' },
    { id: 'Room103', name: 'Huddle B (103)', status: 'online' },
    { id: 'Room104', name: 'Conference (104)', status: 'online' },
  ]);

  logs = signal<string[]>([]);
  
  // Computed signals
  offlineRoomsCount = computed(() => 
    this.rooms().filter(r => r.status !== 'online').length
  );

  // Actions
  updateRoomStatus(roomId: string, newStatus: Room['status']) {
    this.rooms.update(rooms => 
      rooms.map(room => room.id === roomId ? { ...room, status: newStatus } : room)
    );
  }

  addLog(message: string) {
    this.logs.update(logs => [...logs, message]);
  }

  clearLogs() {
    this.logs.set([]);
  }
}
