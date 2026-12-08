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