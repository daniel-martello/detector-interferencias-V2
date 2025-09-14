import React, { useState } from 'react';
import { Sidebar, SidebarSection } from './components/Sidebar';
import { MonitoringTabs } from './components/MonitoringTabs';
import { ConfigurationTab } from './components/ConfigurationTab';

function App() {
  const [activeSection, setActiveSection] = useState<SidebarSection>('monitoring');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const renderContent = () => {
    switch (activeSection) {
      case 'monitoring':
        return <MonitoringTabs />;
      case 'configuration':
        return <ConfigurationTab />;
      default:
        return <MonitoringTabs />;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 flex">
      <Sidebar
        activeSection={activeSection}
        isCollapsed={sidebarCollapsed}
        onSectionChange={setActiveSection}
        onToggleCollapse={() => setSidebarCollapsed(!sidebarCollapsed)}
      />

      <div className="flex-1 flex flex-col">
        <main className="flex-1 p-8">
          {renderContent()}
        </main>
      </div>
    </div>
  );
}

export default App;