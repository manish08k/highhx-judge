import { Client, Analytics, Tracking } from 'appwrite';

const client = new Client()
    .setEndpoint('https://sgp.cloud.appwrite.io/v1')
    .setProject('6b2a0c24003a37bfcb19');

const tracking = new Tracking(
    new Analytics(client),
    '6b33469d001b8e71eae2'
);

tracking.start();

export { tracking };
