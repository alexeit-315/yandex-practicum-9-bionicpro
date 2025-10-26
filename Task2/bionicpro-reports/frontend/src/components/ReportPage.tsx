import React, { useState } from 'react';
import { useKeycloak } from '@react-keycloak/web';

interface ReportData {
  user_id: string;
  report_period: {
    start_date: string;
    end_date: string;
  };
  summary: {
    total_usage_minutes: number;
    avg_response_time_ms: number;
    total_movements: number;
    total_errors: number;
    avg_battery_health: number;
    days_analyzed: number;
  };
  daily_data: Array<{
    report_date: string;
    total_usage_minutes: number;
    avg_response_time_ms: number;
    movements_count: number;
    error_count: number;
    battery_health: number;
  }>;
  generated_at: string;
}

const ReportPage: React.FC = () => {
  const { keycloak, initialized } = useKeycloak();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reportData, setReportData] = useState<ReportData | null>(null);

  const downloadReport = async () => {
    if (!keycloak?.token) {
      setError('Not authenticated');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setReportData(null);

      const response = await fetch(`${process.env.REACT_APP_API_URL}/api/v1/reports/user`, {
        headers: {
          'Authorization': `Bearer ${keycloak.token}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data: ReportData = await response.json();
      setReportData(data);

      // Download as JSON file
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `bionicpro-report-${data.user_id}-${new Date().toISOString().split('T')[0]}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  if (!initialized) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gray-100">
        <div className="text-lg">Loading...</div>
      </div>
    );
  }

  if (!keycloak.authenticated) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen bg-gray-100">
        <div className="p-8 bg-white rounded-lg shadow-md text-center">
          <h1 className="text-2xl font-bold mb-4">BionicPRO Reports</h1>
          <p className="mb-4">Please login to access your prosthesis reports</p>
          <button
            onClick={() => keycloak.login()}
            className="px-6 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 transition-colors"
          >
            Login
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100 py-8">
      <div className="max-w-4xl mx-auto px-4">
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h1 className="text-3xl font-bold text-gray-800">Usage Reports</h1>
              <p className="text-gray-600 mt-2">
                Download your prosthesis usage data for the last 7 days
              </p>
            </div>
            <div className="text-right">
              <p className="text-sm text-gray-600">Welcome, {keycloak.tokenParsed?.preferred_username}</p>
              <button
                onClick={() => keycloak.logout()}
                className="text-sm text-blue-500 hover:text-blue-700 mt-1"
              >
                Logout
              </button>
            </div>
          </div>

          <button
            onClick={downloadReport}
            disabled={loading}
            className={`px-6 py-3 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors font-medium ${
              loading ? 'opacity-50 cursor-not-allowed' : ''
            }`}
          >
            {loading ? (
              <span className="flex items-center">
                <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                Generating Report...
              </span>
            ) : (
              'Download Report (JSON)'
            )}
          </button>

          {error && (
            <div className="mt-4 p-4 bg-red-100 text-red-700 rounded-lg border border-red-200">
              <strong>Error:</strong> {error}
            </div>
          )}
        </div>

        {reportData && (
          <div className="bg-white rounded-lg shadow-md p-6">
            <h2 className="text-2xl font-bold mb-4 text-gray-800">Report Summary</h2>
            
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
              <div className="bg-blue-50 p-4 rounded-lg">
                <h3 className="font-semibold text-blue-800">Total Usage</h3>
                <p className="text-2xl font-bold text-blue-600">
                  {Math.round(reportData.summary.total_usage_minutes / 60 * 10) / 10} hours
                </p>
              </div>
              
              <div className="bg-green-50 p-4 rounded-lg">
                <h3 className="font-semibold text-green-800">Avg Response Time</h3>
                <p className="text-2xl font-bold text-green-600">
                  {reportData.summary.avg_response_time_ms} ms
                </p>
              </div>
              
              <div className="bg-purple-50 p-4 rounded-lg">
                <h3 className="font-semibold text-purple-800">Total Movements</h3>
                <p className="text-2xl font-bold text-purple-600">
                  {reportData.summary.total_movements.toLocaleString()}
                </p>
              </div>
              
              <div className="bg-yellow-50 p-4 rounded-lg">
                <h3 className="font-semibold text-yellow-800">Battery Health</h3>
                <p className="text-2xl font-bold text-yellow-600">
                  {reportData.summary.avg_battery_health}%
                </p>
              </div>
              
              <div className="bg-red-50 p-4 rounded-lg">
                <h3 className="font-semibold text-red-800">Total Errors</h3>
                <p className="text-2xl font-bold text-red-600">
                  {reportData.summary.total_errors}
                </p>
              </div>
            </div>

            <div className="mt-4 text-sm text-gray-600">
              <p><strong>Report Period:</strong> {reportData.report_period.start_date} to {reportData.report_period.end_date}</p>
              <p><strong>Generated:</strong> {new Date(reportData.generated_at).toLocaleString()}</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ReportPage;