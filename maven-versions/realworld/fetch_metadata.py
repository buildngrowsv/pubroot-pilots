#!/usr/bin/env python3
"""Fetch maven-metadata.xml from Maven Central for a fixed list of widely used artifacts and write versions.json
({"group:artifact": [versions in metadata order]}) plus metadata.sha256. Fetched 2026-12-01 EST. Public data only."""
import hashlib, json, re, urllib.request
ARTS = """com.google.guava:guava org.springframework:spring-core com.fasterxml.jackson.core:jackson-databind
org.apache.logging.log4j:log4j-core io.netty:netty-all org.junit.jupiter:junit-jupiter-api junit:junit org.hibernate.orm:hibernate-core
org.hibernate:hibernate-core org.apache.commons:commons-lang3 commons-collections:commons-collections commons-io:commons-io
org.slf4j:slf4j-api ch.qos.logback:logback-classic org.scala-lang:scala-library org.jetbrains.kotlin:kotlin-stdlib
com.squareup.okhttp3:okhttp org.apache.httpcomponents:httpclient org.mockito:mockito-core org.projectlombok:lombok
com.google.code.gson:gson org.yaml:snakeyaml org.postgresql:postgresql com.mysql:mysql-connector-j com.h2database:h2
org.apache.tomcat.embed:tomcat-embed-core org.eclipse.jetty:jetty-server io.grpc:grpc-core com.google.protobuf:protobuf-java
org.apache.kafka:kafka-clients org.springframework.boot:spring-boot org.apache.maven:maven-core org.apache.groovy:groovy
org.codehaus.groovy:groovy org.bouncycastle:bcprov-jdk18on io.projectreactor:reactor-core org.apache.struts:struts2-core
org.apache.camel:camel-core org.glassfish.jersey.core:jersey-server org.apache.zookeeper:zookeeper org.apache.lucene:lucene-core
org.elasticsearch:elasticsearch xerces:xercesImpl org.apache.poi:poi net.bytebuddy:byte-buddy org.assertj:assertj-core
io.quarkus:quarkus-core io.micronaut:micronaut-core org.apache.wicket:wicket-core org.jboss.resteasy:resteasy-core""".split()
out, sums = {}, []
for ga in ARTS:
    g, a = ga.split(":")
    url = f"https://repo1.maven.org/maven2/{g.replace('.', '/')}/{a}/maven-metadata.xml"
    raw = urllib.request.urlopen(url, timeout=60).read()
    out[ga] = re.findall(r"<version>([^<]*)</version>", raw.decode())
    sums.append(f"{hashlib.sha256(raw).hexdigest()}  {ga}")
json.dump(out, open("versions.json", "w"), indent=0)
open("metadata.sha256", "w").write("\n".join(sums) + "\n")
print(len(out), sum(map(len, out.values())))
