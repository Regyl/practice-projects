-- Use the replication settings appropriate for your cluster before applying.
CREATE KEYSPACE IF NOT EXISTS news_reader
WITH replication = {'class': 'NetworkTopologyStrategy', 'datacenter1': 1};

CREATE TABLE IF NOT EXISTS news_reader.posts (
    source text,
    url text,
    title text,
    discovered_at timestamp,
    notification_state text,
    initialized boolean static,
    PRIMARY KEY (source, url)
);
