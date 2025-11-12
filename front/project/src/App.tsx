import { useState } from "react";
import { Sidebar, SidebarSection } from "./components/Sidebar";
import { ToastContainer } from "react-toastify";
import { MonitoringTabs } from "./components/MonitoringTabs";
import { ConfigurationTab } from "./components/ConfigurationTab";
import "react-toastify/dist/ReactToastify.css";

function App() {
  const [activeSection, setActiveSection] =
    useState<SidebarSection>("monitoring");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const renderContent = () => {
    switch (activeSection) {
      case "monitoring":
        return <MonitoringTabs />;
      case "configuration":
        return <ConfigurationTab />;
      default:
        return <MonitoringTabs />;
    }
  };

  return (
    <div className="h-screen bg-gray-50 flex">
      <Sidebar
        activeSection={activeSection}
        isCollapsed={sidebarCollapsed}
        onSectionChange={setActiveSection}
        onToggleCollapse={() => setSidebarCollapsed(!sidebarCollapsed)}
      />

      <div className="flex-1 flex flex-col overflow-hidden">
        <main className="flex-1 overflow-y-auto p-8 max-w-screen">
          {renderContent()}
        </main>
      </div>
      <ToastContainer style={{ zIndex: 1000000 }} position="top-right" />
    </div>
  );
}

export default App;
