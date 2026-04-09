import { Component, input } from '@angular/core';
import { Room } from '../../store/av.store';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-status-card',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div 
        class="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6 flex flex-col items-center justify-center min-h-[160px] backdrop-blur-sm transition-all duration-300 shadow-lg shadow-black/20"
        [ngClass]="{
          'ring-2': room().status !== 'online',
          'ring-red-500/50': room().status === 'offline',
          'ring-yellow-500/50': room().status === 'diagnosing',
          '-translate-y-1': room().status !== 'online'
        }"
      >
        <div class="flex items-center space-x-3 mb-4">
          <div 
            class="w-4 h-4 rounded-full shadow-[0_0_15px_rgba(0,0,0,0.5)] transition-colors duration-300"
            [ngClass]="{
              'bg-green-500': room().status === 'online',
              'bg-red-500': room().status === 'offline',
              'bg-yellow-500': room().status === 'diagnosing',
              'animate-pulse': room().status !== 'online'
            }"
          ></div>
          <h2 class="text-xl font-semibold text-zinc-200">{{ room().name }}</h2>
        </div>
        <p 
          class="text-sm font-medium tracking-wide uppercase transition-colors duration-300"
          [ngClass]="{
            'text-green-400': room().status === 'online',
            'text-red-400': room().status === 'offline',
            'text-yellow-400': room().status === 'diagnosing'
          }"
        >
          {{ room().status }}
        </p>
      </div>
  `
})
export class StatusCardComponent {
  // Signal input
  room = input.required<Room>();
}
