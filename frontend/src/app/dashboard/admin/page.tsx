// frontend/src/app/dashboard/admin/page.tsx
"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function AdminDashboard() {
  const [data, setData] = useState<any>(null);

  const loadData = () => api.get("/admin/overview").then((res) => setData(res.data));

  useEffect(() => {
    loadData();
  }, []);

  const changeRole = async (userId: string, role: string) => {
    await api.patch(`/admin/users/${userId}/role?role=${role}`);
    loadData();
  };

  if (!data) return <div className="p-10">Loading Admin Control Plane...</div>;

  return (
    <div className="max-w-7xl mx-auto px-6 py-10 space-y-8">
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold">Platform Admin & Security Audit</h1>
        <div className="px-4 py-2 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-bold text-sm">
          Active Lab Containers: {data.running_containers}
        </div>
      </div>

      {/* RBAC User Management */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-4">User RBAC Directory</h2>
        <table className="w-full text-left text-sm">
          <thead className="text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2">Name</th>
              <th>Email</th>
              <th>Role</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {data.users.map((u: any) => (
              <tr key={u.id} className="border-b border-slate-800/50">
                <td className="py-3">{u.full_name}</td>
                <td>{u.email}</td>
                <td className="uppercase font-semibold text-emerald-400">{u.role}</td>
                <td>
                  <select
                    value={u.role}
                    onChange={(e) => changeRole(u.id, e.target.value)}
                    className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs"
                  >
                    <option value="student">Student</option>
                    <option value="instructor">Instructor</option>
                    <option value="admin">Admin</option>
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Immutable Security Audit Logs */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-4">Immutable Security Audit Logs</h2>
        <div className="space-y-2 max-h-80 overflow-y-auto font-mono text-xs">
          {data.audit_logs.map((log: any) => (
            <div key={log.id} className="p-2.5 rounded bg-slate-950 border border-slate-800 flex justify-between">
              <span className="text-emerald-400">[{log.action}]</span>
              <span className="text-slate-300">{log.resource}</span>
              <span className="text-slate-500">{log.ip} • {new Date(log.at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}