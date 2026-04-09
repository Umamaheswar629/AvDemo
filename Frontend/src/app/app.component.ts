import { Component, inject } from '@angular/core';
import { AvStore } from './store/av.store';
import { DashboardComponent } from './components/dashboard/dashboard.component';
import { LogsPanelComponent } from './components/logs-panel/logs-panel.component';
import { AvMonitorService } from './services/av-monitor.service';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, DashboardComponent, LogsPanelComponent],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css'
})
export class AppComponent {
  store = inject(AvStore);
  monitorService = inject(AvMonitorService);

  testStatusChange() {
    this.monitorService.triggerRandomIssue();
  }
}
