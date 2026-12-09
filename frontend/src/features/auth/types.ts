export type User = {
    id: string;
    display_name: string;
};

export type GoogleStartRequest = {
    invitation_token?: string;
};

export type GoogleStartResponse = {
    authorization_url: string;
};

export type AuthErrorResponse = {
    detail: string;
};

export type AuthResult =
    | "success" 
    | "cancelled"
    | "failed"
    | "invalid_flow"
    | "unavailable"
    | "invitation_unavailable"
    | "conflict"
    | "account_unavailable";

export type AuthContextType = {
    user: User | null;
    isLoading: boolean;
    isAuthenticated: boolean;
    error: string;
    refreshUser: () => Promise<void>;
    logout: () => Promise<void>;
};
