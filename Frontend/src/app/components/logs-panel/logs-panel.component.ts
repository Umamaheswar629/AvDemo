import { Component, inject, effect, ViewChild, ElementRef } from '@angular/core';
import { AvStore } from '../../store/av.store';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-logs-panel',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="rounded-xl border border-zinc-800 bg-zinc-950 shadow-2xl overflow-hidden flex flex-col h-[400px]">
      <div class="bg-zinc-900 border-b border-zinc-800 px-4 py-3 flex items-center justify-between">
        <div class="flex items-center space-x-2">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 text-indigo-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
          </svg>
          <h3 class="text-zinc-300 font-semibold tracking-wide text-sm">Live AI Agent Trace</h3>
        </div>
        <div class="flex space-x-2">
          <div class="w-3 h-3 rounded-full bg-zinc-700"></div>
          <div class="w-3 h-3 rounded-full bg-zinc-700"></div>
          <div class="w-3 h-3 rounded-full bg-zinc-700"></div>
        </div>
      </div>
      
      <div #logsContainer class="flex-1 overflow-y-auto p-4 font-mono text-sm leading-relaxed space-y-2 bg-[rgba(10,10,15,0.8)] backdrop-blur-md">
        @if (store.logs().length === 0) {
          <div class="text-zinc-600 italic">Waiting for AI agent events...</div>
        }
        @for (log of store.logs(); track $index) {
          <div class="animate-fade-in-up">
            @if (log.includes('ERROR')) {
              <span class="text-red-400">{{ log }}</span>
            } @else if (log.includes('GEMINI') || log.includes('Gemini') || log.includes('RESOLVED')) {
              <span class="text-indigo-400 font-medium">{{ log }}</span>
            } @else if (log.includes('TOOL') || log.includes('Tool')) {
              <span class="text-cyan-400">{{ log }}</span>
            } @else {
              <span class="text-zinc-400">{{ log }}</span>
            }
          </div>
        }
      </div>
    </div>
  `,
  styles: [`
    .animate-fade-in-up {
      animation: fadeInUp 0.3s ease-out forwards;
    }
    @keyframes fadeInUp {
      from { opacity: 0; transform: translateY(5px); }
      to { opacity: 1; transform: translateY(0); }
    }
    /* Custom Scrollbar for the dark theme */
    ::-webkit-scrollbar {
      width: 8px;
    }
    ::-webkit-scrollbar-track {
      background: #09090b; 
    }
    ::-webkit-scrollbar-thumb {
      background: #27272a; 
      border-radius: 4px;
    }
    ::-webkit-scrollbar-thumb:hover {
      background: #3f3f46; 
    }
  `]
})
export class LogsPanelComponent {
  store = inject(AvStore);
  
  @ViewChild('logsContainer') private logsContainer!: ElementRef;

  constructor() {
    // Auto-scroll to bottom whenever logs update
    effect(() => {
      const currentLogs = this.store.logs();
      if (currentLogs.length > 0) {
        setTimeout(() => {
          if (this.logsContainer) {
            this.logsContainer.nativeElement.scrollTop = this.logsContainer.nativeElement.scrollHeight;
          }
        }, 50);
      }
    });
  }
}
