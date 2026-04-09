import { Component, inject } from '@angular/core';
import { AvStore } from '../../store/av.store';
import { StatusCardComponent } from '../status-card/status-card.component';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, StatusCardComponent],
  template: `
    <div class="mb-10">
      <div class="flex items-center justify-between mb-8 pb-4 border-b border-zinc-800">
        <div>
          <h1 class="text-4xl font-extrabold bg-gradient-to-r from-blue-400 via-indigo-500 to-purple-500 bg-clip-text text-transparent tracking-tight">AV Monitor Command Center</h1>
          <p class="text-zinc-400 mt-2 text-lg">Agentic AI Diagnostic System</p>
        </div>
        <div class="text-right">
          <div class="text-sm text-zinc-500 uppercase tracking-wider mb-1">System Status</div>
          <div class="flex items-center space-x-2">
            @if (store.offlineRoomsCount() > 0) {
              <span class="relative flex h-3 w-3">
                <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                <span class="relative inline-flex rounded-full h-3 w-3 bg-red-500"></span>
              </span>
              <span class="text-red-400 font-medium">{{ store.offlineRoomsCount() }} Issue(s) Detected</span>
            } @else {
              <span class="relative inline-flex rounded-full h-3 w-3 bg-green-500 shadow-[0_0_10px_rgba(34,197,94,0.6)]"></span>
              <span class="text-green-400 font-medium">All Systems Nominal</span>
            }
          </div>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        @for (room of store.rooms(); track room.id) {
          <app-status-card [room]="room" />
        }
      </div>
    </div>
  `
})
export class DashboardComponent {
  store = inject(AvStore);
}
