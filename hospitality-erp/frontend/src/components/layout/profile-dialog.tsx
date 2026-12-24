import { useMutation, useQuery } from "@tanstack/react-query";
import { User, Mail, Building, Briefcase, Save, KeyRound } from "lucide-react";
import { useState } from "react";
import { changePassword, getTenantUser, updateTenantUser, type TenantUserDetail } from "../../api";
import { useSessionStore } from "../../store/session";
import { Button } from "../ui/button";
import { Input } from "../ui/input";
import { Field } from "../ui/field";
import { Modal } from "../ui/modal";
import { toast } from "../ui/toast";
import { ConfirmDialog } from "../ui/confirm-dialog";
import { t } from "../../i18n/messages";

interface Props {
  open: boolean;
  onClose: () => void;
  token: string;
  membershipId: string;
}

export function ProfileDialog({ open, onClose, token, membershipId }: Props) {
  const session = useSessionStore((state) => state.session);
  const setSession = useSessionStore((state) => state.setSession);
  const [view, setView] = useState<"profile" | "password">("profile");
  const [showPasswordConfirm, setShowPasswordConfirm] = useState(false);

  const { data: user, isLoading } = useQuery({
    queryKey: ["user", membershipId],
    queryFn: () => getTenantUser(token, membershipId),
    enabled: open,
  });

  const updateProfile = useMutation({
    mutationFn: (data: { display_name?: string; department_id?: string; job_title?: string }) =>
      updateTenantUser(token, membershipId, data),
    onSuccess: () => {
      toast(t("profile.updated"), "success");
    },
    onError: (error: Error) => {
      toast(error.message, "error");
    },
  });

  const changePasswordMutation = useMutation({
    mutationFn: (data: { currentPassword: string; newPassword: string }) =>
      changePassword(token, data.currentPassword, data.newPassword),
    onSuccess: () => {
      toast(t("profile.passwordChanged"), "success");
      setShowPasswordConfirm(false);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      // Password change invalidates all sessions, so we need to logout
      setTimeout(() => {
        window.location.hash = "";
        window.location.reload();
      }, 1500);
    },
    onError: (error: Error) => {
      toast(error.message, "error");
    },
  });

  const [displayName, setDisplayName] = useState(user?.display_name || "");
  const [jobTitle, setJobTitle] = useState(user?.job_title || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  // Update form when user data loads
  if (user && displayName !== user.display_name) {
    setDisplayName(user.display_name);
    setJobTitle(user.job_title || "");
  }

  function handleProfileSave(e: React.FormEvent) {
    e.preventDefault();
    updateProfile.mutate({ display_name: displayName, job_title: jobTitle || undefined });
  }

  function handlePasswordChange(e: React.FormEvent) {
    e.preventDefault();
    if (newPassword !== confirmPassword) {
      toast(t("profile.passwordMismatch"), "error");
      return;
    }
    if (newPassword.length < 8) {
      toast(t("profile.passwordTooShort"), "error");
      return;
    }
    setShowPasswordConfirm(true);
  }

  function confirmPasswordChange() {
    changePasswordMutation.mutate({ currentPassword, newPassword });
  }

  return (
    <>
      <Modal open={open} onClose={onClose} title={t("profile.title")} size="md">
        {isLoading ? (
          <div className="py-8 text-center text-muted">{t("common.loading")}</div>
        ) : (
          <div className="space-y-6">
            {/* User summary */}
            <div className="flex items-center gap-4 rounded-card bg-canvas p-4">
              <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-brand-soft text-brand-strong">
                <User size={20} aria-hidden="true" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="font-semibold text-ink">{user?.display_name || session?.email}</p>
                <p className="text-sm text-muted">{session?.email}</p>
              </div>
            </div>

            {/* View tabs */}
            <div className="flex gap-2 border-b border-line">
              <button
                type="button"
                onClick={() => setView("profile")}
                className={`px-4 py-2 text-sm font-medium transition-colors ${
                  view === "profile"
                    ? "border-b-2 border-brand text-brand-strong"
                    : "text-muted hover:text-ink"
                }`}
              >
                {t("profile.profileTab")}
              </button>
              <button
                type="button"
                onClick={() => setView("password")}
                className={`flex items-center gap-2 px-4 py-2 text-sm font-medium transition-colors ${
                  view === "password"
                    ? "border-b-2 border-brand text-brand-strong"
                    : "text-muted hover:text-ink"
                }`}
              >
                <KeyRound size={14} aria-hidden="true" />
                {t("profile.passwordTab")}
              </button>
            </div>

            {view === "profile" && (
              <form onSubmit={handleProfileSave} className="space-y-4">
                <Field label={t("profile.displayName")} icon={User}>
                  <Input
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    placeholder={t("profile.displayNamePlaceholder")}
                  />
                </Field>

                <Field label={t("profile.email")} icon={Mail}>
                  <Input value={session?.email || ""} disabled className="bg-canvas" />
                </Field>

                {user?.department_name && (
                  <Field label={t("profile.department")} icon={Building}>
                    <Input value={user.department_name} disabled className="bg-canvas" />
                  </Field>
                )}

                <Field label={t("profile.jobTitle")} icon={Briefcase}>
                  <Input
                    value={jobTitle}
                    onChange={(e) => setJobTitle(e.target.value)}
                    placeholder={t("profile.jobTitlePlaceholder")}
                  />
                </Field>

                <div className="flex justify-end gap-2 pt-4">
                  <Button type="button" variant="secondary" onClick={onClose}>
                    {t("common.cancel")}
                  </Button>
                  <Button type="submit" disabled={updateProfile.isPending}>
                    <Save size={14} className="mr-2" aria-hidden="true" />
                    {t("common.save")}
                  </Button>
                </div>
              </form>
            )}

            {view === "password" && (
              <form onSubmit={handlePasswordChange} className="space-y-4">
                <Field label={t("profile.currentPassword")} icon={KeyRound}>
                  <Input
                    type="password"
                    value={currentPassword}
                    onChange={(e) => setCurrentPassword(e.target.value)}
                    placeholder={t("profile.currentPasswordPlaceholder")}
                    required
                  />
                </Field>

                <Field label={t("profile.newPassword")} icon={KeyRound}>
                  <Input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder={t("profile.newPasswordPlaceholder")}
                    required
                    minLength={8}
                  />
                </Field>

                <Field label={t("profile.confirmPassword")} icon={KeyRound}>
                  <Input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder={t("profile.confirmPasswordPlaceholder")}
                    required
                    minLength={8}
                  />
                </Field>

                <p className="text-xs text-muted">{t("profile.passwordHint")}</p>

                <div className="flex justify-end gap-2 pt-4">
                  <Button type="button" variant="secondary" onClick={onClose}>
                    {t("common.cancel")}
                  </Button>
                  <Button
                    type="submit"
                    variant="danger"
                    disabled={changePasswordMutation.isPending || !currentPassword || !newPassword}
                  >
                    <KeyRound size={14} className="mr-2" aria-hidden="true" />
                    {t("profile.changePassword")}
                  </Button>
                </div>
              </form>
            )}
          </div>
        )}
      </Modal>

      <ConfirmDialog
        open={showPasswordConfirm}
        title={t("profile.passwordChangeConfirmTitle")}
        description={t("profile.passwordChangeConfirmDescription")}
        confirmLabel={t("profile.changePassword")}
        onCancel={() => setShowPasswordConfirm(false)}
        onConfirm={confirmPasswordChange}
      />
    </>
  );
}
